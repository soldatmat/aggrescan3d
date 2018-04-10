#!/usr/bin/env python
# -*- coding: utf-8 -*-
from flask import Flask

app = Flask(__name__)
app.config.from_pyfile('gui_config')

import viewsutils
import views
import db_manager
import job_handling

