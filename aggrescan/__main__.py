#!/usr/bin/env python
import sys,shutil
import logger
from newRunJob import Job
import optparser as opt
import traceback as _tr

_name = "Main"

def runProgram():
    try:
        options = opt.parse(options=sys.argv[1:])
        logger.setup(log_level=options['verbose'], remote=options['remote'], work_dir=options["work_dir"])
        a = Job(config=options)
        try:
            a.runJob()
            logger.info(module_name="Main", msg="Simulation completed successfully.")
        except KeyboardInterrupt:
            logger.info(module_name=_name,msg="Interrupted by user")
        except Exception as e:
            logger.critical(module_name=_name,
                            msg="Unhandled Exception caught: %s." % e.message)
            if logger.get_log_level() > 2:
                logger.info(module_name=_name,
                            msg="Verbosity higher than 2 - raising the Exception to provide traceback.")
                raise
            else:
                logger.exit_program()

        finally:
            if logger.get_log_level() < 3:
                shutil.rmtree(a.get_tempdir(),ignore_errors=True)
                logger.log_file(module_name=_name, msg="Removing temporary files")
            else:
                logger.log_file(module_name=_name, msg="Verbosity higher than 2 - temporary files kept in %s" % a.get_tempdir())
            logger.close_log()

    except logger.AggrescanError as custom_error:
        logger.exit_program(module_name=custom_error.name,
                        msg=custom_error.logger_msg,
                        traceback=_tr.format_exc(),
                        exc=custom_error)

