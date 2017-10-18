#!/usr/bin/env python
import sys,shutil
import logger
from newRunJob import Job
import optparser as opt

_name = "Main"

def runProgram():
    options = opt.parse(options=sys.argv[1:])
    logger.setup_logger(new_level=options['verbose'],new_stream=options['output'])
    a = Job(config=options)
    try:
        a.runJob()
        logger.info(module_name="Main", msg="Simulation completed successfully.")
    except KeyboardInterrupt:
        logger.info(module_name=_name,msg="Interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.critical(module_name=_name,
                                        msg="Unhandled Exception caught: %s. Raising" % e.message)
        raise

    finally:
        if logger.log_level < 3:
            shutil.rmtree(a.get_tempdir())
            logger.log_file(module_name=_name, msg="Removing temporary files")
        else:
            logger.log_file(module_name=_name, msg="Verbosity higher than 2 - temporary files kept in %s" % a.get_tempdir())
        logger.close_log()


