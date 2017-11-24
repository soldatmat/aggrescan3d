import os
import shutil
import logger
from os.path import join, abspath
from subprocess import Popen, PIPE
from glob import glob
import json
import tarfile
from postProcessing import prepare_output
from collections import OrderedDict

_name = "CABS"

def run_cabs(pdb_input="input.pdb", work_dir=".", cabs_dir=".", cabs_config='',n_models=12):
    real_work_dir = work_dir
    os.chdir(real_work_dir)
    cabs_work_dir = "CABS_sim"  # Create a folder where the dynamic part is contained
    try:
        os.mkdir("models")
        os.mkdir("stats")
        os.mkdir(cabs_work_dir)
        shutil.copyfile(pdb_input, os.path.join(cabs_work_dir,
                                                pdb_input))  # keep the original input pdb intact, have a copy for simulation
    except OSError:
        pass  # Most likely the folder and the file already exist.  Shouldn't happen in production
    real_cabs_dir = os.path.abspath(cabs_work_dir)
    os.chdir(cabs_work_dir)
    logger.info(module_name="CABS",
                msg="Running CABS flex simulation")
    cabs_cmd = _prepare_command(pdb_input=pdb_input, cabs_dir=cabs_dir,cabs_config=cabs_config, n_models=n_models)

    logger.debug(module_name="CABS",
                 msg="CABS ran with: %s" % " ".join(cabs_cmd))
    out, err = Popen(cabs_cmd, stdout=PIPE, stderr=PIPE).communicate()
    if err:
        with open("CABSerr", 'w') as f:
            f.write(err)
    shutil.copyfile(pdb_input, join("output_pdbs", pdb_input))
    os.chdir("output_pdbs")
    models = glob("model*.pdb")
    top = ""
    max_avg = -100
    averages = {}
    for model in models:
        model_path = abspath(model)
        self.run_asa(target=model_path, working_dir=join(real_cabs_dir, "output_pdbs"))
        self.runAggrescan(target=model_path, working_dir=join(real_cabs_dir, "output_pdbs"))
        stats = prepare_output(work_dir=join(real_cabs_dir, "output_pdbs"), final=False, model_name=model.split(".")[0])
        current_avg = stats["All"]["avg_value"]
        averages[model] = current_avg
        if current_avg > max_avg:  # scores are negative
            max_avg = stats["All"]["avg_value"]
            top = model
        shutil.move("A3D.csv", join(real_work_dir, "stats", model.split(".")[0] + ".csv"))
        shutil.move(model, join(real_work_dir, "models", model))
    self.run_asa(target=pdb_input, working_dir=join(real_cabs_dir, "output_pdbs"))
    self.runAggrescan(target=pdb_input, working_dir=join(real_cabs_dir, "output_pdbs"))
    stats = prepare_output(work_dir=join(real_cabs_dir, "output_pdbs"), final=False, model_name=pdb_input.split(".")[0])
    current_avg = stats["All"]["avg_value"]
    averages[pdb_input] = current_avg
    if current_avg > max_avg:  # scores are negative
        top = pdb_input
    shutil.move("A3D.csv", join(real_work_dir, "stats", pdb_input.split(".")[0] + ".csv"))
    shutil.move(pdb_input, join(real_work_dir, "models", pdb_input))

    with open('averages', 'w') as avg:
        json.dump(_sort_dict(my_dict=averages), avg)
    os.chdir("../")
    shutil.move("plots/RMSF_seq.png", "../CABSflex_rmsd.png")
    shutil.move("plots/RMSF.csv", "../CABSflex_rmsd.txt")
    os.chdir("../")
    shutil.copyfile(pdb_input, "pre_cabs.pdb")
    shutil.copyfile(join("models", top.strip()), "folded.pdb")
    pymol_cmd = [os.path.join(self.program_dir, "pymol_sup.sh"), "pre_cabs.pdb", "folded.pdb"]
    out, err = Popen(pymol_cmd, stdout=PIPE, stderr=PIPE).communicate()
    if err:
        logger.warning(module_name="Pymol",
                       msg="Pymol reports an error: %s" % err)
    try:
        shutil.copyfile("superimposed.png", "CABSflex_supe.png")
    except (shutil.Error, IOError):
        logger.critical(module_name="Pymol",
                        msg="Pymol failed to create a superimposed image for input and "
                            "most aggregation prone CABS model")

    shutil.copyfile(join(real_cabs_dir, "output_pdbs", "averages"), "averages")
    if logger.get_log_level() >= 3:
        logger.log_file(module_name="CABS",
                        msg="Saving top CABS models as %s" % "models.tar.gz")
        with tarfile.open("models.tar.gz", "w:gz") as tar:
            tar.add("models", arcname=os.path.sep)
        logger.log_file(module_name="CABS",
                        msg="Saving Aggrescan3D statistics for all CABS models as %s" % "stats.tar.gz")
        with tarfile.open("stats.tar.gz", "w:gz") as tar:
            tar.add("stats", arcname=os.path.sep)
    shutil.rmtree("stats", ignore_errors=True)
    shutil.rmtree("models", ignore_errors=True)
    shutil.rmtree(cabs_work_dir, ignore_errors=True)


def _prepare_command(pdb_input="input.pdb", cabs_dir=".", cabs_config='',n_models=12):
    """Prepare CABS settings according to user input"""
    cabs_cmd = []
    if cabs_dir:
        cabs_cmd.extend(["python", cabs_dir, "flex"])
    else:
        cabs_cmd.append("CABSflex")
    if cabs_config:
        cabs_cmd.extend(["-c", cabs_config])
    else:
        cabs_cmd.extend(["--mc-steps", "2", "--mc-cycles", "2",
                        "--mc-annealing", "2", "--replicas", "12", "--remote",
                        "--image-file-format", "png", "-v", "4"])
    cabs_cmd.extend(["--input", pdb_input, "--clustering-medoids", str(n_models), "--aa-rebuild", "--remote"])
    return cabs_cmd


def _check_output():
    """Check if all the required files were created"""
    pass


def _sort_dict(my_dict):
    """Return a reverse-sorted by value, OrderedDict of a regular dictionary with number values"""
    new_dict = OrderedDict()
    for key, value in sorted(my_dict.iteritems(), key=lambda (k, v): (v, k), reverse=True):
        new_dict[key] = value
    return new_dict
