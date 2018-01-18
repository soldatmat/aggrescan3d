#!/usr/bin/env python
import os
import shutil
import re
import json
from subprocess import Popen, PIPE
from os.path import exists, isdir, join, isfile
import logger
import pdb
from postProcessing import prepare_output
from analysis import aggregation_analysis as analyze
from dynamic_module import run_cabs
from foldx_module import FoldxWrap as fold
from glob import glob

__all__ = ["Job"]
_name = "runJob"


# TODO ogarnac configReadme porzadnie
# TODO wiki
# TODO Re-write the optparser?
'''
Note to future self:
Pdb files fate during simulation is as follows:
original_input.pdb is kept during all the simulation and then renamed as input.pdb 
input.pdb is the foldx result at each simulation stage, and is the "current" file
folded.pdb is a product of calculations usually soon renamed to input.pdb
output.pdb is the final product of the simulation 
Whole thing is a mess mostly due to how foldx works
'''


class Job:
    def __init__(self, config):
        for argName,argValue in config.items():
            setattr(self,argName, argValue)
            logger.debug(module_name=_name, msg="Setting %s to %s" % (argName, argValue))
        self.config = config
        if exists(self.work_dir): # TODO przeniesc handling gowna z folderami do loggera zeby elegancko zamknal morde
            if not isdir(self.work_dir):
                raise logger.AggrescanError('Selected working directory: %s already exists and is not a directory. Quitting.' % self.work_dir,
                                            module_name=_name,
                                            work_dir_error = True)
            if self.overwrite and isfile(join(self.work_dir, "output.pdb")):
                raise logger.AggrescanError("The --overwrite options was seen. "
                                            "\nStopping the program to avoid overwriting files (workdir exists and contains output.pdb).",
                                            module_name=_name,
                                            work_dir_error = True)
            else:
                logger.warning(module_name=_name,
                               msg='Working directory already exists (possibly overwriting previous results -ow to prevent this behavior)')
        else:
            try:
                os.mkdir(self.work_dir)
            except OSError:
                raise logger.AggrescanError("Could not create working directory at %s" % self.work_dir,
                                            module_name= _name,
                                            work_dir_error = True)
        try:
            os.mkdir(self.tmp_dir)
        except OSError:
            pass

        self.save_config(config=config)


    def runJob(self):
        if self.foldx:
            self.foldx_handler = fold(foldx_dir=self.foldx, script_dir=self.program_dir)
        to_display = self.chain or "all"
        logger.info(module_name=_name, msg='Starting aggrescan3d job on: %s with %s chain(s) selected' % (self.protein, to_display))
        logger.info(module_name=_name, msg="Creating pdb object from: %s" % self.protein)
        pdbObj = pdb.Pdb(self.protein, output=join(self.work_dir,'input.pdb'), chain=self.chain)
        pdbObj.validate()
        pdbObj.savePdbFile(path=join(self.work_dir, "original_input.pdb"))
        pdbObj.savePdbFile(path=join(self.tmp_dir, "input.pdb"))
        if self.mutate:
            if self.foldx:
               mutation = self.findMutations(pdbObj=pdbObj)
               self.foldx_handler.build_mutant(working_dir=self.tmp_dir, mutation_list=mutation)
            else:
                raise logger.AggrescanError("FoldX required for mutation analysis. To run aggrescan on a mutant without FoldX"
                                            " provide a mutant pdb file and run Aggrescan3D on it.",
                                            module_name=_name)

        if self.foldx:
            self.foldx_handler.minimize_energy(working_dir=self.tmp_dir)
        else:
            logger.info(module_name=_name,
                        msg="FoldX not utilized. Treating input pdb file as it was already optimized.")
            pdbObj.savePdbFile(path=join(self.tmp_dir, "folded.pdb"))

        if self.dynamic:
            os.chdir(self.work_dir)
            shutil.move(join(self.tmp_dir, "folded.pdb"), "input.pdb")
            run_cabs(config=self.config)
            shutil.move(join(self.work_dir, "folded.pdb"), join(self.tmp_dir, "folded.pdb"))
        analyze(config=self.config, target="folded.pdb", working_dir=self.tmp_dir, agg_work_dir=self.work_dir)
        if self.movie:
            self.createMovie()
        self.postProcessing(work_dir=self.tmp_dir, final=True, model_name="folded")
        self.cleanup()


    def runMutation(self, mutate=""):
        os.chdir(self.tmp_dir)
        logger.to_file(filename="individual_list.txt", content=mutate)

        foldInputM= re.sub("input","RepairPDB_input", self.fold_input)
        foldInputM = re.sub("<RepairPDB>#;",
                             "<Stability>#;\n<BuildModel>#,individual_list.txt;",
                             foldInputM)

        foldBuildModel = "buildModel.txt"
        logger.to_file(filename=foldBuildModel, content=foldInputM)

        fold_cmd = [join(self.fold_dir,"foldx"),"-runfile", self.foldConfigFile]
        self._run_foldx(cmd=fold_cmd, msg="Preparing mutant structure by repairing the input pdb file", outfile="repairMutant.out")

        fold_cmd = [join(self.fold_dir,"foldx"),"-runfile", foldBuildModel]
        self._run_foldx(cmd=fold_cmd, msg="Building mutant model", outfile="buildMutant.out")

        shutil.move("input.pdb",join(self.work_dir,"preMutation.pdb"))
        shutil.move("RepairPDB_input.pdb","input.pdb")
        try:
            shutil.move("RepairPDB_input_1.pdb","input.pdb")
        except IOError:
            pass

        with open("Dif_BuildModel_RepairPDB_input.fxout",'r') as enelog:
            d = enelog.readlines()[-1]
            d = d.split()[1] + " kcal/mol"
            logger.to_file(filename=join(self.work_dir,"MutantEnergyDiff"),content=d)

        try:
            os.mkdir(join(self.work_dir,"foldxOutput"))
        except OSError:
            logger.log_file(module_name=_name,msg="Couldn't create foldxOutput folder (probably already exists)")

        shutil.move("Stability_RepairPDB_input.fxout",join(self.work_dir,"foldxOutput/Stability_RepairPDB_input.fxout"))
        shutil.move("Dif_BuildModel_RepairPDB_input.fxout",join(self.work_dir,"foldxOutput/Dif_BuildModel_RepairPDB_input.fxout"))

    def minimize_energy(self):
        os.chdir(self.tmp_dir)
        fold_cmd = [join(self.fold_dir, "foldx"), "-runfile", self.foldConfigFile]
        self._run_foldx(cmd=fold_cmd, msg="Starting FoldX energy minimalization", outfile="finalRepair.out")
        try:
            shutil.move("RepairPDB_input_1.pdb",join(self.work_dir, "folded.pdb"))
        except IOError:
            pass
        shutil.move("RepairPDB_input.pdb", join(self.work_dir, "folded.pdb"))
        shutil.move("RepairPDB_input.fxout", "foldxout.pdb")
        return

    def _run_foldx(self, cmd='', msg='', outfile=''):
        '''Assumes its run in / called from the tmp directory'''
        logger.info(module_name="FoldX", msg=msg)
        logger.debug(module_name="FoldX", msg="Starting FoldX with %s" % " ".join(cmd))
        out,err = Popen(cmd,stdout=PIPE, stderr=PIPE).communicate()
        if err: logger.warning(module_name="FoldX", msg=err)
        logger.to_file(filename=outfile, content=out, allow_err=False)

    def postProcessing(self, work_dir="", final=True, model_name="folded"):
        '''
        '''
        prepare_output(work_dir=work_dir, final=final, model_name=model_name)
        try:
            os.chdir(self.tmp_dir)
            sedCmd = ["sed -i \'/^TER /d\' output.pdb"] #remove lines starting with TER
            out,err = Popen(sedCmd,stdout=PIPE,stderr=PIPE,shell=True).communicate()
            if err: logger.warning(module_name="sed",msg="sed reports an error while processing output.pdb: %s" % err)
            os.chdir(self.program_dir)
        except:
            logger.critical(module_name="sed",
                                msg="sed failed, most likely output.pdb file was not generated due to a previous error")

    def findMutations(self, pdbObj=None):
        chain_numbering = pdbObj.getChainIdxResname()
        t = json.loads(chain_numbering)
        to_mutate = []
        for row in self.mutate:
            oi = str(row['idx'])
            on = str(row['oldres'])
            nn = str(row['newres'])
            ch = str(row['chain'])
            found = False
            try:
                for r in t[ch]:
                    if r['resname'] == on and r['chain'] == ch \
                            and r['residx'] == oi:
                        to_mutate.append(on + ch + oi + nn)
                        found = True
                        break
            except KeyError:
                logger.warning(module_name=_name, msg="Mutation %s likely tried to mutate a chain that doesn't exist." %json.dumps(row))
                logger.info(module_name=_name, msg="Available chains: %s" % t.keys())

            if not found:
                logger.warning(module_name=_name, msg="Could not find the requested mutation: %s" % json.dumps(row))
        if len(to_mutate) == 0:
            raise logger.AggrescanError("Mutations table provided but parsing failed",
                                        module_name=_name)
        mutation = ",".join(to_mutate).strip() + ";"
        logger.debug(module_name=_name, msg="Mutation list: %s" % mutation)
        return mutation

    def cleanup(self):
        """Move output from the temporary directory to work directory before the former is deleted"""
        os.chdir(self.tmp_dir)
        shutil.move(join(self.tmp_dir, "A3D.csv"), join(self.work_dir, "A3D.csv"))
        shutil.move(join(self.tmp_dir, "output.pdb"), join(self.work_dir, "output.pdb"))
        shutil.move(join(self.work_dir, "original_input.pdb"), join(self.work_dir, "input.pdb"))
        extensions = [".svg", ".png"]
        for ext in extensions:
            for f in glob("*%s" % ext):
                shutil.move(f, join(self.work_dir, f))


    def save_config(self,config):
        tmp = ""
        for argName,argValue in config.items():
            if type(argValue) == list:
                for mutation in argValue:
                    tmp += json.dumps(mutation)+"\n" #assuming its a mutation entry, which should be dumps'able
            elif argValue:
                tmp +="%s : %s\n" % (argName, argValue)
        logger.to_file(filename=join(self.work_dir, "config.ini"), content=tmp)

    def createMovie(self):
        '''First uses paintit.py to create movie frame png, then run avconv to create a movie'''
        os.chdir(self.tmp_dir)
        pymCmd = "pymol -qc %s -- s input.pdb input_output ." % join(self.program_dir, "paintit.py")
        logger.debug(module_name="pyMol", msg="Pymol ran with: %s" % pymCmd)

        try:
            out,err = Popen(pymCmd,stdout=PIPE,stderr=PIPE,shell=True).communicate()
            if err:
                logger.critical(module_name="pyMol",
                                        msg="Pymol encountered an error: %s Movie creation failed." % err.strip("\n"))
                return
        except OSError as e:
            logger.debug(module_name="pyMol", msg="Exception caught: %s" % e)
            logger.critical(module_name="pyMol", msg="OSError while launching pymol. Perhaps it's not installed?")
            return

        self.movie = self.movie.strip()
        if self.movie == "mp4":
            avCmd = 'avconv  -r 8 -i mov%05d.png  -vcodec libx264 -pix_fmt yuv420p -profile:v baseline -preset slower -crf 18 -vf "scale=trunc(in_w/2)*2:trunc(in_h/2)*2" clip.mp4'
            logger.info(module_name="Movie",msg="Creting movie with %s format" % self.movie)
        elif self.movie == "webm":
            avCmd = 'avconv  -r 8 -i mov%05d.png -c:v libvpx -c:a libvorbis -pix_fmt yuv420p -b:v 2M -crf 5 -vf "scale=trunc(in_w/2)*2:trunc(in_h/2)*2" clip.webm'
            logger.info(module_name="Movie",msg="Creting movie with %s format" % self.movie)
        else:
            logger.warning(module_name="Movie",msg="Wrong movie format specified: %s Using webm instead." % self.movie)
            avCmd = 'avconv  -r 8 -i mov%05d.png -c:v libvpx -c:a libvorbis -pix_fmt yuv420p -b:v 2M -crf 5 -vf "scale=trunc(in_w/2)*2:trunc(in_h/2)*2" clip.webm'
            self.movie = "webm"

        try:
            logger.debug(module_name="Avconv", msg="Avconv ran with: %s" % avCmd)
            out,err = Popen(avCmd,stdout=PIPE, stderr=PIPE, shell=True).communicate()
            if err:
                logger.debug(module_name="Avconv",
                                    msg="Avconv output: %s" % err.strip("\n"))
            if self.movie == "mp4":
                shutil.move("clip.mp4", join(self.work_dir,"clip.mp4"))
            else:
                shutil.move("clip.webm", join(self.work_dir,"clip.webm"))

        except OSError as e:
            logger.critical(module_name="Avconv", msg="OSError while launching avconv. Perhaps it's not installed?")
            logger.debug(module_name="Avconv", msg="Exception caught: %s" % e)

        except IOError as e2:
            logger.critical(module_name="Avconv", msg="Couldn't move the clip to working directory. Movie creation likely failed")
            logger.debug(module_name="Avconv", msg="Exception caught: %s" % e2)

        finally:
                fileList = os.listdir(self.tmp_dir)
                for f in fileList:
                    if ".png" in f:
                        os.remove(f)

    def get_tempdir(self):
        return self.tmp_dir
