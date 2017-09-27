#!/usr/bin/env python
import sys
import logger
from newRunJob import Job
import optparser as opt
from pkg_resources import resource_filename

def runProgram():
    options = opt.parse(options=sys.argv[1:])
    logger.setup_log_level(new_level=options['verbose'])
    a = Job(config=options)
    a.runJob()
    logger.info(module_name="Main",msg="Simulation completed successfully. Quitting.")

