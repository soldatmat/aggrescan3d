#!/usr/bin/env python
# -*- coding: utf-8 -*-
import multiprocessing as mp
from subprocess import Popen, PIPE
from collections import OrderedDict
import os
import re
import shutil
import logger

_name = "Auto_mut"
# Define some variables that dictate how some properties of this - maybe they get to be parameters in the future
_score_threshold = 0.2  # How high an A3D score has to be for the residue to be considered for mutation
_target_mutations = ["E", "K", "D", "R"]  # Glutamic acid, lysine,  aspartic acid, arginine


def run_auto_mutation(work_dir, options, foldx_loc):
    n_mutations = options[0]
    n_processes = options[1]
    to_exclude = []     # Not to worry about it even exists
    if len(options) > 2:
        to_exclude = options[2]
    pool = mp.Pool(n_processes)
    mutations = _mutation_list(work_dir=work_dir, excluded_list=to_exclude, n_mutations=n_mutations)
    if not mutations:
        return
    pool.map(_run_job, [(i, foldx_loc, work_dir) for i in mutations])
    to_clean = _analyze_results(work_dir=work_dir, output_file="Mutations_summary.csv", mutation_list=mutations)
    _cleanup(work_dir=work_dir, to_clean=to_clean)


def _mutation_list(work_dir, excluded_list, n_mutations):
    scores = _parse_a3dcsv(os.path.join(work_dir, "A3D.csv"))
    mutation_list = []
    counter = 0
    for residue, value in scores.items():
        if value > _score_threshold and residue[1:] not in excluded_list:
            mutation_list.extend(["%s%s%s" % (residue[0], i, residue[1:]) for i in _target_mutations])
            logger.info(module_name=_name, msg="Residue number %s from chain %s and a score of %.3f selected "
                                               "for automated muatation" % (residue[1:-1], residue[-1], value))
            counter += 1
            if counter >= n_mutations:
                break
        elif value > _score_threshold and residue[1:] in excluded_list:
            logger.info(module_name=_name, msg="Residue number %s from chain %s and a score of %.3f omitted "
                                               "from automated muatation (excluded by the user)." % (residue[1:-1], residue[-1], value))
    if not mutation_list:
        logger.critical(module_name=_name, msg="Couldn't find residues suitable for automated mutations (exceeding a "
                                               "threshold of %.2f). No automated mutations performed." % _score_threshold)
    return mutation_list


def _parse_a3dcsv(filepath):  #TODO this is done on muttiple occasions so maybe should be unified somwhere
    """
    Return an OrderedDict of label:score type. The dict is sorted by score so highest is on top
    """
    pattern = re.compile(r"^(.*),(.*),(.*),(.*),(.*)$", re.M)
    scores = OrderedDict()
    with open(filepath, 'r') as f:
        data = pattern.findall(f.read().replace("\r", ""))[1:]  #
    for line in data:
        label = line[3] + line[2] + line[1]  # One letter code + residue ID + chain ID (the mutation syntax)
        aggScore = float(line[4])
        scores[label] = aggScore
    scores = OrderedDict(sorted(scores.items(), key=lambda x: x[1], reverse=True))
    return scores


def _run_job(args):
    """
    Run a single A3D job with a specific mutation
    args go as follows: mutation code, FoldX location, main job's work dir
    """
    os.chdir(args[2])
    cmd = ["aggrescan", "-i", "output.pdb", "-v", "1", "-w", args[0], "-m", args[0], "-f", args[1]]
    Popen(cmd, stderr=PIPE, stdout=PIPE).communicate()


def _analyze_results(work_dir, output_file, mutation_list):
    """
    Analyze the results and select all of those that are not relevant on keeping top X mutations and return the rest
    to the cleaner that will get rid of them, but keeping their scores in the output_file
    """
    unnecessary_results = []
    return unnecessary_results


def _cleanup(work_dir, to_clean):
    pass
