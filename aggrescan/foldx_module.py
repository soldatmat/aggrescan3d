import os
import shutil
import logger
from subprocess import PIPE, Popen
from os.path import join, isfile

_name = "FoldX"


class FoldxWrap:
    """
    Expects a path to folder with FoldX binary and rotabase.txt files and a script dir with repairPDB.txt file
    If the file is not present in scripts dir, the class will attempt to create it
    This class can be used to run energy minimization and mutant creation with foldx
    """
    def __init__(self, foldx_dir="/home/olek/tests/aggrescan3d/aggrescan/data/FoldX3.0", script_dir="", work_dir=""):
        self.bin_dir = foldx_dir
        self.script_dir = script_dir
        self.fold_config = join(self.script_dir, "repairPDB.txt")
        self.mut_fold_config = join(self.script_dir, "buildModel.txt")
        self.agg_work_dir = work_dir
        try:
            self._check_files()
        except logger.FoldXError:
            raise

    def minimize_energy(self, working_dir="", cleanup=True):
        try:
            os.chdir(working_dir)
        except OSError:
            raise logger.FoldXError("FoldX run in a non-existing directory %s" % working_dir)
        if not isfile(join(working_dir, "input.pdb")):
            raise logger.FoldXError("input.pdb file not present if FoldX working directory %s" % working_dir)
        try:
            os.symlink(join(self.bin_dir, "rotabase.txt"), join(working_dir, "rotabase.txt"))
            os.symlink(join(self.script_dir, "repairPDB.txt"), join(working_dir, "repairPDB.txt"))
        except OSError:
            pass
        fold_cmd = [join(self.bin_dir, "foldx"), "-runfile", "repairPDB.txt"]
        self._run_foldx(cmd=fold_cmd, msg="Starting FoldX energy minimalization", outfile="finalRepair.out")
        shutil.move("RepairPDB_input.fxout", "foldxout.pdb")
        if cleanup:
            try:
                shutil.move("RepairPDB_input_1.pdb", "folded.pdb")
            except IOError:
                pass
            shutil.move("RepairPDB_input.pdb", "folded.pdb")
            self._cleanup()

    def build_mutant(self, working_dir="", mutation_list=""):
        os.chdir(working_dir)
        logger.to_file(filename="individual_list.txt", content=mutation_list)
        self.minimize_energy(working_dir=working_dir, cleanup=False)
        _cmd = [join(self.bin_dir, "foldx"), "-runfile", self.mut_fold_config]
        self._run_foldx(cmd=_cmd, msg="Building mutant model", outfile="buildMutant.out")
        shutil.move("RepairPDB_input.pdb", "input.pdb")
        try:
            shutil.move("RepairPDB_input_1.pdb", "input.pdb")
        except IOError:
            pass
        self._cleanup(mut=True)

    @staticmethod
    def _run_foldx(cmd, msg='', outfile=''):
        """Assumes the directory it's run from contains """
        logger.info(module_name="FoldX", msg=msg)
        logger.debug(module_name="FoldX", msg="Starting FoldX with %s" % " ".join(cmd))
        out, err = Popen(cmd, stdout=PIPE, stderr=PIPE).communicate()
        if err:
            logger.warning(module_name="FoldX", msg=err)
        logger.to_file(filename=outfile, content=out, allow_err=False)

# TODO proper cleanup handling this is a mess + is this even necessary?
    def _cleanup(self, mut=False):
        """Remove symlinks and unnecessary files from a directory after a run"""
        os.unlink("rotabase.txt")
        os.unlink("repairPDB.txt")
        os.remove("finalRepair.out")
        os.remove("foldxout.pdb")
        if mut:
            with open("Dif_BuildModel_RepairPDB_input.fxout", 'r') as enelog:
                d = enelog.readlines()[-1]
                d = d.split()[1] + " kcal/mol"
                logger.to_file(filename=join(self.agg_work_dir, "MutantEnergyDiff"), content=d)

            try:
                os.mkdir(join(self.agg_work_dir, "foldxOutput"))
            except OSError:
                logger.log_file(module_name=_name, msg="Couldn't create foldxOutput folder (probably already exists)")
            os.remove("individual_list.txt")
            shutil.move("Stability_RepairPDB_input.fxout",
                        join(self.agg_work_dir, "foldxOutput/Stability_RepairPDB_input.fxout"))
            shutil.move("Dif_BuildModel_RepairPDB_input.fxout",
                        join(self.agg_work_dir, "foldxOutput/Dif_BuildModel_RepairPDB_input.fxout"))

    def _check_files(self):
        if not isfile(join(self.bin_dir,"rotabase.txt")) or not isfile(join(self.bin_dir,"foldx")):
            raise logger.FoldXError("Provided FoldX directory (%s) misses either %s or %s " % (self.bin_dir, "rotabase.txt", "foldx") +
                                    "files which are required for the program to run.")
        if not isfile(self.fold_config):
            try:
                self._recover_script()
            except logger.FoldXError:
                raise

        if not isfile(self.mut_fold_config):
            try:
                self._recover_mut_script()
            except logger.FoldXError:
                raise

    def _recover_script(self):
        """Re-write the repairPDB file in case something goes wrong"""
        fold_script = (
            "<TITLE>FOLDX_runscript;\n"
            "<JOBSTART>#;\n"
            "<PDBS>input.pdb;\n"
            "<BATCH>#;\n"
            "<COMMANDS>FOLDX_commandfile;\n"
            "<RepairPDB>#;\n"
            "<END>#;\n"
            "<OPTIONS>FOLDX_optionfile;\n"
            "<Temperature>298;\n"
            "<R>#;\n"
            "<pH>7;\n"
            "<IonStrength>0.050;\n"
            "<water>-CRYSTAL;\n"
            "<metal>-CRYSTAL;\n"
            "<VdWDesign>2;\n"
            "<OutPDB>true;\n"
            "<pdb_hydrogens>false;\n"
            "<END>#;\n"
            "<JOBEND>#;\n"
            "<ENDFILE>#;\n")
        try:
            with open(self.fold_config, "w") as f:
                f.write(fold_script)
        except IOError:
            raise logger.FoldXError("FoldX requires %s file to be present." % self.fold_config +
                                    "If default settings are used it should be in data folder inside aggrescan directory." +
                                    "Attempted to re-write the file %s to %s but failed" % (self.fold_config, self.script_dir))

    def _recover_mut_script(self):
        """Re-write the buildModel file in case something goes wrong"""
        fold_mut_script = (
            "<TITLE>FOLDX_runscript;\n"
            "<JOBSTART>#;\n"
            "<PDBS>RepairPDB_input.pdb;\n"
            "<BATCH>#;\n"
            "<COMMANDS>FOLDX_commandfile;\n"
            "<Stability>#;\n"
            "<BuildModel>#,individual_list.txt;\n"
            "<END>#;\n"
            "<OPTIONS>FOLDX_optionfile;\n"
            "<Temperature>298;\n"
            "<R>#;\n"
            "<pH>7;\n"
            "<IonStrength>0.050;\n"
            "<water>-CRYSTAL;\n"
            "<metal>-CRYSTAL;\n"
            "<VdWDesign>2;\n"
            "<OutPDB>true;\n"
            "<pdb_hydrogens>false;\n"
            "<END>#;\n"
            "<JOBEND>#;\n"
            "<ENDFILE>#;\n")
        try:
            with open(self.mut_fold_config, "w") as f:
                f.write(fold_mut_script)
        except IOError:
            raise logger.FoldXError("FoldX mutation requires %s file to be present." % self.mut_fold_config +
                                    "If default settings are used it should be in data folder inside aggrescan directory." +
                                    "Attempted to re-write the file %s to %s but failed" % (self.mut_fold_config, self.script_dir))
