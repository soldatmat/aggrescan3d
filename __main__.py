#!/usr/bin/env python
import sys
import logger
from newRunJob import Job
import optparser as opt

options = opt.parse(options=sys.argv[1:])
logger.setup_log_level(new_level=options['verbose'])
a = Job(config=options)
a.runJob()
logger.info(module_name="Main",msg="Simulation completed successfully. Quitting.")
# logger.exit_program(traceback=False)
