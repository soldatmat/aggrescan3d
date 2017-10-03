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
    try:
        a.runJob()
    except KeyboardInterrupt:
        logger.info(module_name="Main",msg="Interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.exit_program(module_name="Main",
                                        msg="Unexpected Exception caught: %s" % e.message,
                            exc=e)
    logger.info(module_name="Main",msg="Simulation completed successfully. Quitting.")

