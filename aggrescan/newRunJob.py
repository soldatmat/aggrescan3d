#!/usr/bin/env python
import os
import shutil
from subprocess import Popen,PIPE
from os.path import exists, isdir, join, abspath,isfile
import logger
import pdb
import AggPlot
import appendA3DToPdb as aatp
import re,json
from agg3D import run as runAggrescan3D


__all__=["Job"]
_name = "runJob"



class Job:

    def __init__(self,config):
        for argName,argValue in config.items():
            setattr(self,argName,argValue)
            logger.debug(module_name=_name,msg="Setting %s to %s" % (argName,argValue))

        self.work_dir = abspath(self.work_dir)
        self.tmp_dir = join(self.work_dir,"tmp")


        if exists(self.work_dir):
            if not isdir(self.work_dir):
                logger.exit_program(module_name=_name,
                                    msg='Selected working directory: %s already exists and is not a directory. Quitting.' % self.work_dir,
                                    traceback=False)
            if self.overwrite and isfile(join(self.work_dir,"output.pdb")):
                logger.exit_program(module_name=_name,
                                    msg="The --overwrite options was seen. \nStopping the program to avoid overwriting files (workdir exists and contains output.pdb).",
                                    traceback=False)
            else:
                logger.warning(module_name=_name,
                               msg='Working directory already exists (possibly overwriting previous results -ow to prevent this behavior)')
        else:
            os.mkdir(self.work_dir)
        try:
            os.mkdir(self.tmp_dir)
        except OSError:
            pass

        self.save_config(config=config)
        self.fold_dir = join(self.program_dir, "FoldX3.0")
        self.fold_input = (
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
        self.foldConfigFile = join(self.tmp_dir,"repairPDB.txt")
        logger.to_file(filename=self.foldConfigFile,content=self.fold_input,allowErr=False)

    def runJob(self):
        logger.info(module_name=_name,msg='Starting aggrescan3d job on: %s' % self.protein)
        logger.info(module_name=_name, msg="Creating pdb object from: %s" % self.protein)
        pdbObj = pdb.Pdb(self.protein,output=join(self.work_dir,'input.pdb'),chain=self.chain)
        pdbObj.validate()
        pdbObj.savePdbFile(path=join(self.tmp_dir,"input.pdb"))
        shutil.copyfile(join(self.program_dir,"rotabase.txt"),join(self.tmp_dir,"rotabase.txt"))

        if self.mutate:
           mutation = self.findMutations(pdbObj=pdbObj)
           self.runMutation(mutate=mutation)

        if self.dynamic:
            #TODO implement when new cabsflex is available
            pass
        else:
            self.runAnalysis()
            if self.naccess:
                self.runNaccess()
            else:
                self.runFreeSasa()
            self.runAggrescan()
            if self.movie:
                self.createMovie()
            self.postProcessing()
            self.cleanup()

    def runMutation(self,mutate=""):
        os.chdir(self.tmp_dir)
        logger.to_file(filename="individual_list.txt",content=mutate)

        foldInputM= re.sub("input","RepairPDB_input",self.fold_input)
        foldInputM = re.sub("<RepairPDB>#;",
                             "<Stability>#;\n<BuildModel>#,individual_list.txt;",
                             foldInputM)

        foldBuildModel = "buildModel.txt"
        logger.to_file(filename=foldBuildModel, content=foldInputM)

        fold_cmd = [join(self.fold_dir,"foldx"),"-runfile", self.foldConfigFile]
        self.runFoldx(cmd=fold_cmd,msg="Preparing mutant structure by repairing the input pdb file",outfile="repairMutant.out")

        fold_cmd = [join(self.fold_dir,"foldx"),"-runfile", foldBuildModel]
        self.runFoldx(cmd=fold_cmd,msg="Building mutant model",outfile="buildMutant.out")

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

    def runAnalysis(self):
        os.chdir(self.tmp_dir)
        fold_cmd = [join(self.fold_dir,"foldx"),"-runfile", self.foldConfigFile]
        self.runFoldx(cmd=fold_cmd,msg="Starting final FoldX energy minimalization",outfile="finalRepair.out")
        try:
            shutil.move("RepairPDB_input_1.pdb",join(self.work_dir,"folded.pdb"))
        except IOError:
            pass
        shutil.move("RepairPDB_input.pdb",join(self.work_dir,"folded.pdb"))
        shutil.move("RepairPDB_input.fxout","foldxout.pdb")
        return

    def runFoldx(self,cmd='',msg='',outfile=''):
        '''Assumes its run in / called from the tmp directory'''
        logger.info(module_name="FoldX", msg=msg)
        logger.debug(module_name="FoldX", msg="Starting FoldX with %s" % " ".join(cmd))
        out,err = Popen(cmd,stdout=PIPE,stderr=PIPE).communicate()
        if err: logger.warning(module_name="FoldX", msg=err)
        logger.to_file(filename=outfile, content=out, allowErr=False)

    def postProcessing(self):
        '''
        Attempts to catch any exception that might occur and raises it if the program is run with verbosity = 3
        '''
        try:
            plotData = AggPlot.get_scores(join(self.tmp_dir,"A3D.csv"))
            AggPlot.makePlots(data=plotData,workDir=self.work_dir)
        except Exception as e:
            if logger.log_level > 2:
                logger.exit_program(module_name="AggPlot",msg="Plotting failed, due to following error:",exc=e)
            logger.critical(module_name="AggPlot", msg="Plotting failed")

        try:
            aatp.doMagic(a3d=join(self.tmp_dir,"A3D.csv"),pdb=join(self.work_dir,"folded.pdb"),workDir=self.work_dir)
        except Exception as e:
            if logger.log_level > 2:
                logger.exit_program(module_name="AATP", msg="Appending Aggrescan results to pdb failed, due to following error:", exc=e)
            logger.critical(module_name="AATP", msg="Appending Aggrescan results to pdb failed")
        try:
            os.chdir(self.work_dir)
            sedCmd = ["sed -i \'/^TER /d\' output.pdb"]
            out,err = Popen(sedCmd,stdout=PIPE,stderr=PIPE,shell=True).communicate()
            if err: logger.warning(module_name="sed",msg="sed reports an error while processing output.pdb: %s" % err)
            os.chdir(self.program_dir)
        except:
            logger.critical(module_name="sed",
                                msg="sed failed, most likely output.pdb file was not generated due to a previous error")

    def findMutations(self,pdbObj=None):
        chain_numbering = pdbObj.getChainIdxResname()
        t = json.loads(chain_numbering)
        to_mutate = []
        for row in self.mutate:
            oi = str(row['idx'])
            on = str(row['oldres'])
            nn = str(row['newres'])
            ch = str(row['chain'])
            found = False
            for r in t[ch]:
                if r['resname'] == on and r['chain'] == ch \
                        and r['residx'] == oi:
                    to_mutate.append(on + ch + oi + nn)
                    found = True
                    break
            if not found:
                logger.warning(module_name=_name, msg="Could not find the requested mutation: %s" % json.dumps(row))
        if len(to_mutate) == 0:
            logger.exit_program(module_name=_name, msg="Mutations table provided but parsing failed")
        mutation = ",".join(to_mutate).strip() + ";"
        logger.debug(module_name=_name, msg="Mutation list: %s" % mutation)
        return mutation

    def cleanup(self):
        shutil.move(join(self.tmp_dir,"A3D.csv"),join(self.work_dir,"A3D.csv"))
        try:
            if logger.log_level < 2:
                shutil.rmtree(self.tmp_dir)
                logger.info(module_name=_name, msg="Removing tmp directory")
            else:
                logger.log_file(module_name=_name, msg="Verbosity higher than 1 - temporary files kept in %s" % self.tmp_dir)
        except OSError as e:
            logger.exit_program(module_name=_name,msg="Failed to remove temporary files. Quitting.",exc=e)

    def runAggrescan(self):
        os.chdir(self.work_dir)
        logger.info(module_name=_name, msg="Starting Aggrescan3D" )
        logger.debug(module_name=_name,msg="Running Aggrescan3D program on %s" % abspath("folded.pdb"))
        matrixDir = join(self.program_dir,"matrices","aggrescan.mat")
        out = runAggrescan3D("folded.pdb",matrixDir,self.distance, self.tmp_dir,naccess=self.naccess)
        logger.to_file(filename=join(self.tmp_dir, "input_output"), content=out, allowErr=False)
        os.chdir(self.program_dir)
        pass

    def runFreeSasa(self):
        os.chdir(self.tmp_dir)
        sasaDir = join(self.program_dir,"freesasa-2.0.1","src","freesasa")
        sasaCmd = [sasaDir,"--resolution", "100",join(self.work_dir,"folded.pdb"), "--radii", "naccess", "--format", "pdb","--format","rsa"]
        logger.debug(module_name="freeSasa", msg="Starting freeSasa with %s" % " ".join(sasaCmd))
        out,err = Popen(sasaCmd,stdout=PIPE,stderr=PIPE).communicate()
        if err: logger.exit_program(module_name="freeSasa",msg="freeSasa encountered an error: %s Quitting." % err.strip("\n"),traceback=False)
        logger.to_file(filename="sasa.out",content=out,allowErr=False)
        os.chdir(self.program_dir)
        return

    def runNaccess(self):
        os.chdir(self.tmp_dir)
        naccessDir = join(self.program_dir,"naccess2.1.1","naccess")
        naccessCmd = [naccessDir,join(self.work_dir,"folded.pdb"), "-p", "1.4", "-z", "0.05"]
        logger.debug(module_name=_name,msg="running naccess program with %s" % " ".join(naccessCmd))
        out,err = Popen(naccessCmd,stdout=PIPE,stderr=PIPE).communicate()
        if err: logger.exit_program(module_name="Naccess",msg="Naccess encountered an error: %s Quitting." % err.strip("\n"),traceback=False)
        try:
            for msg in out.split("\n"):
                if msg:
                    logger.debug(module_name="Naccess",msg=msg)
        except AttributeError:
            pass

        os.chdir(self.program_dir)
        return

    def save_config(self,config):
        tmp = ""
        for argName,argValue in config.items():
            if type(argValue) == list:
                for mutation in argValue:
                    tmp += json.dumps(mutation)+"\n" #assuming its a mutation entry, which should be dumps'able
            elif argValue:
                tmp +="%s : %s\n" % (argName,argValue)
        logger.to_file(filename=join(self.work_dir,"config.ini"),content=tmp )

    def createMovie(self):
        '''First uses paintit.py to create movie frame png, then run avconv to create a movie'''
        os.chdir(self.tmp_dir)
        pymCmd = "pymol -qc %s -- s input.pdb input_output ." % join(self.program_dir,"paintit.py")
        logger.debug(module_name="pyMol",msg="Pymol ran with: %s" % pymCmd)

        try:
            out,err = Popen(pymCmd,stdout=PIPE,stderr=PIPE,shell=True).communicate()
            if err:
                logger.critical(module_name="pyMol",
                                        msg="Pymol encountered an error: %s Movie creation failed." % err.strip("\n"))
                return
        except OSError as e:
            logger.debug(module_name="pyMol",msg="Exception caught: %s" % e)
            logger.critical(module_name="pyMol",msg="OSError while launching pymol. Perhaps it's not installed?")
            return
        logger.debug(module_name="Pymol",msg="Pymol returned: \n%s" % out)
        #TODO tylko jedn typ pliku, do wybrania z opcji 
	self.movie = self.movie.strip()
	if self.movie == "mp4":
	    avCmd = 'avconv  -r 8 -i mov%05d.png  -vcodec libx264 -pix_fmt yuv420p -profile:v baseline -preset slower -crf 18 -vf "scale=trunc(in_w/2)*2:trunc(in_h/2)*2" clip.mp4' 
            logger.info(module_name="Movie",msg="Creting movie with %s format" % self.movie)
        elif self.movie == "webm":
	    avCmd = 'avconv  -r 8 -i mov%05d.png -c:v libvpx -c:a libvorbis -pix_fmt yuv420p -b:v 2M -crf 5 -vf "scale=trunc(in_w/2)*2:trunc(in_h/2)*2" clip.webm'	
            logger.info(module_name="Movie",msg="Creting movie with %s format" % self.movie)
	else:
	    logger.warning(module_name="Movie",msg="Wrong movie format specified: %s Using webm instead." % self.movie)
            self.movie = "webm"

        try:
            logger.debug(module_name="Avconv", msg="Avconv ran with: %s" % avCmd)
            out,err = Popen(avCmd,stdout=PIPE, stderr=PIPE,shell=True).communicate()
            if err:
                logger.debug(module_name="Avconv",
                                    msg="Avconv output: %s" % err.strip("\n"))
	    if self.movie == "mp4":
	        shutil.move("clip.mp4", join(self.work_dir,"clip.mp4"))
 	    else:
                shutil.move("clip.webm", join(self.work_dir,"clip.webm"))

        except OSError as e:
            logger.critical(module_name="Avconv",msg="OSError while launching avconv. Perhaps it's not installed?")
            logger.debug(module_name="Avconv",msg="Exception caught: %s" % e)

        except IOError as e2:
            logger.critical(module_name="Avconv", msg="Couldn't move the clip to working directory. Movie creation likely failed")
            logger.debug(module_name="Avconv",msg="Exception caught: %s" % e2)

        finally:
                fileList = os.listdir(self.tmp_dir)
                for f in fileList:
                    if ".png" in f:
                        os.remove(f)

    def get_tempdir(self):
        return self.tmp_dir
                # def runAggrescanOldBinary(self):
    #     os.chdir(self.work_dir)
    #     matrixDir = join(self.program_dir,"matrices","aggrescan.mat")
    #     aggCmd = [join(self.program_dir,"aggrescan_3D"),"folded.pdb", matrixDir, str(self.distance), self.tmp_dir ]
    #     out,err = Popen(aggCmd, stdout=PIPE,stderr=PIPE).communicate()
    #     if err:
    #         logger.critical(module_name="Aggrescan",msg=err)
    #         logger.exit_program(module_name="Aggrescan",msg="Aggrescan encountered an error. Quitting.",traceback=False)
    #     logger.to_file(filename=join(self.tmp_dir,"input_output"),content=out,allowErr=False)
    #     os.chdir(self.program_dir)
