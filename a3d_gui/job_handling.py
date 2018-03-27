#!/usr/bin/env python
# -*- coding: utf-8 -*-


from a3d_gui import app
from utils import query_db
import os
import tarfile
import psutil
from os.path import join, isfile, exists
from subprocess import Popen, PIPE
from glob import glob
from flask import Response


_static_file_list = set(["A3D.csv", "output.pdb"])
_dynamic_file_list = set(["CABSflex_rmsf.png", "CABSflex_rmsf.csv", "CABSflex_supe.png",
                      "models.tar.gz", "stats.tar.gz", "averages"])
_other_files = set(["Aggrescan.log", "Aggrescan.error", "input.pdb", "input.pdb.gz", "clip.webm", "models.tar.gz",
                    "stats.tar.gz", "config.ini", "output.pdb", "MutantEnergyDiff"])


def run_job(working_dir):
    curr_dir = os.path.abspath(os.curdir)      # save the working dir of server app, otherwise it loses track of the db
    os.chdir(working_dir)
    process = Popen(["aggrescan", "-c", "config.ini"],
                    stdout=open("/dev/null", 'w'),
                    stderr=open("/dev/null", 'w'),
                    preexec_fn=os.setpgrp)    # hopefully the prevents the job from dying with the server
    os.chdir(curr_dir)
    return process.pid


@app.route('/_kill_job/<jid>', methods=['GET'])
def kill_job(jid):
    """Kill the aggrescan process and all its children, set status to error"""
    proc_pid = query_db("SELECT pid FROM user_queue WHERE jid=?", [jid])[0][0]
    try:
        process = psutil.Process(proc_pid)
        if process.name() == "aggrescan" and process.is_running():
            for proc in process.children(recursive=True):
                proc.terminate()
            process.terminate()
            query_db("UPDATE user_queue SET status='error' WHERE jid=?", [jid], insert=True)
            return Response("Job killed", status="200", content_type="plain/text")
        else:
            return Response("Coulnd't stop the job. The pid assigned to it no "
                            "longer points to an active aggrescan job.",
                            status="400", content_type="plain/text")
    except psutil.Error:
        return Response("Coulnd't stop the job. Either the job is already dead "
                        "or you dont have permissions to kill it.",
                        status="400", content_type="plain/text")


def stop_and_delete(jid):
    """Kill the aggrescan process and all its children, and delete all the aggrescan files"""
    proc_pid = query_db("SELECT pid FROM user_queue WHERE jid=?", [jid])[0][0]
    kill(proc_pid)
    delete_files(jid)


def is_running(proc_pid):
    try:
        process = psutil.Process(proc_pid)
        if process.name() == "aggrescan" and process.is_running():
            return True
        return False
    except psutil.Error:    # This could be expanded for Access and Zombie Errors
        return False



def check_jobs(*jobs):
    """
    Attempt to check the job's status. Whether the job is done, missing files, an error occurred, etc
    :param jobs: a list of job_ids
    :return:
    """
    for jid in jobs:
        done = False    # helper to reduce the number of ifs
        working_dir = query_db("SELECT working_dir FROM user_queue WHERE jid=?", [jid])[0][0]
        job_pid = query_db("SELECT pid FROM user_queue WHERE jid=?", [jid])[0][0]
        if is_running(job_pid):
            query_db("UPDATE user_queue SET status='running' WHERE jid=?", [jid], insert=True)
        elif not exists(working_dir):
            query_db("UPDATE user_queue SET status='missing_files' WHERE jid=?", [jid], insert=True)
        elif isfile(join(working_dir, "Aggrescan.error")):
            query_db("UPDATE user_queue SET status='error' WHERE jid=?", [jid], insert=True)
        else:
            details = query_db("SELECT dynamic, mutate FROM project_details WHERE jid=?", [jid], one=True)
            files_in_dir = set([os.path.basename(i) for i in glob(join(working_dir, "*"))])
            if details['dynamic']:  # attempt to deduct if the job is running or the files are simply not present in the working dir
                missing_files = len(_static_file_list - files_in_dir) + len(_dynamic_file_list - files_in_dir)
                if missing_files == 0:
                    query_db("UPDATE user_queue SET status='done' WHERE jid=?", [jid], insert=True)
                    prepare_files(working_dir)
                    done = True
                else:
                    query_db("UPDATE user_queue SET status='missing_files' WHERE jid=?", [jid], insert=True)
            else:
                if _static_file_list - files_in_dir:  # "since two most important files are present we assume the job is done"
                    query_db("UPDATE user_queue SET status='missing_files' WHERE jid=?", [jid], insert=True)
                else:
                    query_db("UPDATE user_queue SET status='done' WHERE jid=?", [jid], insert=True)
                    done = True
            if details['mutate'] and done:
                try:
                    with open(join(working_dir, "MutantEnergyDiff"), 'r') as f:
                        mut_energy_dif = f.read().split()[0].strip()
                    query_db("UPDATE project_details SET mutt_energy_diff=? WHERE jid=?",
                             [mut_energy_dif, jid], insert=True)
                except IOError:
                    query_db("UPDATE user_queue SET status='missing_files' WHERE jid=?", [jid], insert=True)
    if len(jobs) == 1:
        return done


def prepare_files(working_dir):
    """Move some files around to make it easier for the pseudo server"""
    with tarfile.open(join(working_dir, "models.tar.gz"), 'r:gz') as tar:
        tar.extractall()


def delete_files(job_id):
    """Delete all aggrescan files in the working directory. If the directory is then empty it is also removed."""
    n_models = 12 # TODO customizable number of models for the gui
    working_dir = query_db("SELECT working_dir FROM user_queue WHERE jid=?", [job_id])[0][0]
    chains = query_db("SELECT chains FROM project_details WHERE jid=?", [job_id])[0][0]
    files = ["%s.png" % i for i in chains]
    files.extend(["%s.svg" % i for i in chains])
    files.extend(["model_%d.pdb" % i for i in range(n_models)])
    files.extend(["model_%d.pdb" % i for i in range(n_models)])

    files_in_dir = [i for i in glob(working_dir+"/*") if isfile(i)]
    print files_in_dir