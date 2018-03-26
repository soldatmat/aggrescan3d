#!/usr/bin/env python
# -*- coding: utf-8 -*-


from a3d_gui import app
from utils import query_db
import os
import tarfile
from os.path import join, isfile, exists
from subprocess import Popen, PIPE
from glob import glob

_static_file_list = set(["A3D.csv", "output.pdb"])
_dynamic_file_list = set(["CABSflex_rmsf.png", "CABSflex_rmsf.csv", "CABSflex_supe.png",
                      "models.tar.gz", "stats.tar.gz"])


def run_job(working_dir):
    curr_dir = os.path.abspath(os.curdir)      # save the working dir of server app, otherwise it loses track of the db
    os.chdir(working_dir)
    Popen(["aggrescan", "-c", "config.ini"],
          stdout=open("/dev/null", 'w'),
          stderr=open("/dev/null", 'w'),
          preexec_fn=os.setpgrp)    # hopefully the prevents the job from dying with the server
    os.chdir(curr_dir)


def check_jobs(*jobs):
    """
    Attempt to check the job's status. Whether the job is done, missing files, an error occurred, etc
    :param jobs: a list of job_ids
    :return:
    """
    for jid in jobs:
        done = False    # helper to reduce the number of ifs
        working_dir = query_db("SELECT working_dir FROM user_queue WHERE jid=?", [jid])[0][0]
        if not exists(working_dir):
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
    pass