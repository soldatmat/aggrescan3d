import os
from os.path import join, abspath
from subprocess import PIPE, Popen
from aggrescan_3d import run as run_aggrescan_3d
import logger

_name = "Analysis"


def aggregation_analysis(config, target="input.pdb", working_dir=".",agg_work_dir=""):
    """Takes Aggrescaan3D Job class config as an argument and should never change it"""
    os.chdir(working_dir)  # Just in case one of the programs handles abspaths poorly
    if config["naccess"]:
        _run_naccess(target=target, working_dir=working_dir, program_dir=config["program_dir"], agg=agg_work_dir)
    else:
        _run_free_sasa(target=target, working_dir=working_dir, program_dir=config["program_dir"], agg=agg_work_dir)
    _run_aggrescan(target=target, working_dir=working_dir, config=config)


def _run_aggrescan(target, working_dir, config):
    """
    Takes target pdb file, working directory for analysis
    and aggrescan config dict as arguments so need the two in sync
    """
    logger.info(module_name=_name, msg="Starting Aggrescan3D on %s" % target.split("/")[-1])
    logger.debug(module_name=_name, msg="Running Aggrescan3D program on %s" % abspath(target))
    matrixDir = join(config["program_dir"], "matrices", "aggrescan.mat")
    out = run_aggrescan_3d(target, matrixDir, config["distance"], working_dir, naccess=config["naccess"])
    logger.to_file(filename=join(config["tmp_dir"], "input_output"), content=out, allow_err=False)


def _run_free_sasa(target="folded.pdb", working_dir=".", program_dir="", agg=""):
    sasa_dir = join(program_dir, "freesasa-2.0.1", "src", "freesasa")
    sasa_cmd = [sasa_dir, "--resolution", "100", target, "--radii", "naccess", "--format", "pdb", "--format", "rsa"]
    logger.debug(module_name="freeSasa", msg="Starting freeSasa with %s" % " ".join(sasa_cmd))
    out, err = Popen(sasa_cmd, stdout=PIPE, stderr=PIPE).communicate()
    if err:
        _fname = join(agg, "ErrorLog")
        logger.to_file(_fname, content=err)
        raise logger.ASAError(program_name="freeSasa", filename=_fname)
    logger.to_file(filename="sasa.out", content=out, allow_err=False)


def _run_naccess(target="folded.pdb", working_dir=".", program_dir="", agg=""):
    naccess_dir = join(program_dir, "naccess2.1.1", "naccess")
    naccess_cmd = [naccess_dir, target, "-p", "1.4", "-z", "0.05"]
    logger.debug(module_name=_name, msg="running naccess program with %s" % " ".join(naccess_cmd))
    out, err = Popen(naccess_cmd, stdout=PIPE, stderr=PIPE).communicate()
    if err:
        _fname = join(agg,"ErrorLog")
        logger.to_file(filename=_fname, content=err)
        raise logger.ASAError(program_name="Naccess", filename=_fname)
    try:
        for msg in out.split("\n"):
            if msg:
                logger.debug(module_name="Naccess", msg=msg)
    except AttributeError:
        pass
