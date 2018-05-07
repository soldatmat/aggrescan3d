#!/usr/bin/env python
# -*- coding: utf-8 -*-
import os
import subprocess
flask_loc = os.path.dirname(os.path.abspath(__file__))
try:
    from flask import Flask
    app = Flask(__name__)
    config = dict(PAGINATION=45,
                  DATABASE='a3d_gui/a3d_database.db',
                  STATIC=os.path.join(flask_loc, 'static'),
                  PICTURES=os.path.join(flask_loc, 'pictures'),
                  USERJOB_DIRECTORY=os.path.join(flask_loc, 'computations'),
                  DEBUG=True,
                  SECRET_KEY="This_apps_super_secret_key")

    app.config.update(config)

    import viewsutils
    import views
    import db_manager
    import job_handling

except ImportError:
    subprocess.Popen(["pip", "install", "-r", os.path.join(flask_loc, "requirements.txt")]).communicate()
    print ""
    print "The program attempted to install necessary packages. Re-run this script to run the app."
    print "Note, the script will fail if you don't have pip installed. If that is the case please" \
          " visit https://pip.pypa.io/en/stable/installing/ for instructions on how to install it."
    print ""

