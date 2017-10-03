#!/usr/bin/env python
import sys,shutil
import logger
from newRunJob import Job
import optparser as opt

_name = "Main"

def runProgram():
    options = opt.parse(options=sys.argv[1:])
    logger.setup_log_level(new_level=options['verbose'])
    a = Job(config=options)
    try:
        a.runJob()
    except KeyboardInterrupt:
        logger.info(module_name=_name,msg="Interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.exit_program(module_name=_name,
                                        msg="Unexpected Exception caught: %s" % e.message,
                            exc=e)
    finally:
        if logger.log_level < 3:
            shutil.rmtree(a.get_tempdir())
            logger.info(module_name=_name, msg="Removing temporary files")
        else:
            logger.log_file(module_name=_name, msg="Verbosity higher than 2 - temporary files kept in %s" % a.get_tempdir())
    logger.info(module_name="Main",msg="Simulation completed successfully. Quitting.")

