#!/usr/bin/env python
# -*- coding: utf-8 -*-

from a3d_gui import app
from flask import render_template, g, request, Response, send_from_directory, abort
import os
import re
from wand.image import Image
from utils import query_db


@app.teardown_appcontext
def close_db(error):
    """Closes the database again at the end of the request."""
    if hasattr(g, 'sqlite_db'):
        g.sqlite_db.close()


@app.errorhandler(404)
def page_not_found(error):
    app.logger.warning('Page not found (IP: '+request.remote_addr+') '+request.url)
    return render_template('page_not_found.html', code="404"), 404


@app.errorhandler(500)
def page_error(error):
    app.logger.warning('Page not found (IP: '+request.remote_addr+') '+request.url)
    return render_template('page_not_found.html', code="500"), 500


# This function fixes a mismatch between new csv format and interactive js plotting
# Its here becouse I dont want to mess with js
@app.route('/compute_static/<jobid>/a3d.csv')
def compute_static_a3dtable(jobid):
    o = ""
    with open(os.path.join(app.config['USERJOB_DIRECTORY'], jobid,
                           "A3D.csv")) as fw:
        for line in fw:
            line = line.replace("chain", "ch")
            line = line.replace("residue_name", "resn")
            line = line.replace("residue", "resi")
            o += line.replace("protein,", "").replace("folded,", "")
        return Response(o, status=200, mimetype='text/csv')


@app.route('/compute_static/<jobid>/<folder>/<filename>')
def ustatic_folder(jobid, folder, filename):
    data_dir = query_db("SELECT working_dir FROM user_queue WHERE \
            jid=?", [jobid], one=True)[0]
    d = os.path.abspath(os.path.join(data_dir, folder))
    s = os.path.join(d, filename)
    if os.path.exists(s):
        return send_from_directory(d, filename)
    else:
        abort(404)


@app.route('/compute_static/<jobid>/<filename>')
def ustatic(jobid, filename):
    data_dir = query_db("SELECT working_dir FROM user_queue WHERE \
            jid=?", [jobid], one=True)[0]
    s = os.path.join(data_dir, filename)
    if os.path.exists(s):
        return send_from_directory(data_dir, filename)
    else:
        abort(404)


@app.route('/favicon.ico')
def favicon():
    return send_from_directory(os.path.join(app.root_path, 'static', 'img'),
                               'favicon.png', mimetype='image/png')

@app.route('/contact')
def index_contact():
    return render_template('contact.html')


@app.route('/learn_more')
def learn_more():
    return render_template('_learn_more.html')


@app.route('/tutorial_txt')
def tutorial_txt():
    return render_template('tutorial_text.html')


@app.route('/tutorial')
def tutorial():
    return render_template('_tutorial.html')

