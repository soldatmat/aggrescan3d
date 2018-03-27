#!/usr/bin/env python
# -*- coding: utf-8 -*-

from a3d_gui import app
from flask import render_template, g, request, Response, send_from_directory, abort
import os
import re
from wand.image import Image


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


@app.route('/compute_static/<jobid>/input.pdb.gz')
def compute_static(jobid):
    return send_from_directory(app.config['USERJOB_DIRECTORY'] +
                               "/"+jobid, "input.pdb.gz")
    # TODO co jesli filename bedzie do nadrzednych


@app.route('/compute_static/<jobid>/table.txt')
def comp_txt(jobid):
    if not os.path.isfile(os.path.join(app.config['USERJOB_DIRECTORY'], jobid, "A3D.csv")):
        abort(404)
    with open(os.path.join(app.config['USERJOB_DIRECTORY'], jobid,
                           "A3D.csv")) as fw:
        rec = re.compile(r"^(.*),(.*),(.*),(.*),(.*)$", re.M)
        d = rec.findall(fw.read().replace("\r", ""))[1:]
        o = ""
        for row in d:
            o += "%5s %5s %5s %15s\n" % (row[1], row[2], row[3], row[4])
        return Response(o, status=200, mimetype='text/plain')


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


@app.route('/compute_static/<jobid>/a3d_table.csv')
def download_a3dtable(jobid):
    o = ""
    with open(os.path.join(app.config['USERJOB_DIRECTORY'], jobid,
                           "A3D.csv")) as fw:
        for line in fw:
            o += line.replace("protein,", "").replace("folded,", "")
        return Response(o, status=200, mimetype='text/csv')


@app.route('/compute_static/<jobid>/<chain>/plot.png')
def compute_static_png(jobid, chain):
    return send_from_directory(app.config['USERJOB_DIRECTORY']+"/"+jobid,
                               chain+".png")


@app.route('/compute_static/<jobid>/<chain>/plot.svg')
def compute_static_svg(jobid, chain):
    return send_from_directory(app.config['USERJOB_DIRECTORY']+"/"+jobid,
                               chain+".svg")


@app.route('/compute_static/<jobid>/<folder>/<filename>')
def ustatic_folder(jobid, folder,filename):
    d = os.path.abspath(os.path.join(app.config['USERJOB_DIRECTORY'], jobid,folder))
    s = os.path.join(d, filename)
    if os.path.exists(s):
        return send_from_directory(d, filename)
    else:
        abort(404)


@app.route('/compute_static/<jobid>/<filename>')
def ustatic(jobid, filename):
    d = os.path.abspath(os.path.join(app.config['USERJOB_DIRECTORY'], jobid))
    s = os.path.join(d, filename)
    if os.path.exists(s):
        return send_from_directory(d, filename)
    else:
        abort(404)


@app.route('/robots.txt')
def robots():
    return Response("User-agent: *\nDisallow: /job/", mimetype='text/plain')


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


# convert svg to png
@app.route('/convert/<jid>/<format>', methods=['POST', 'GET'])
def conv2png(jid, format):
    if format == 'svg':
        svg_data = request.form.get('svgdata', '')
        chain = request.form.get('inpchains', '').strip()
        r = Response(svg_data, mimetype='image/svg+xml')
        r.headers.add('Content-Disposition', 'attachment',
                      filename='A3D_'+jid+'_chain_'+chain+'.svg')
        return r
    elif format == 'png':
        svg_data = request.form.get('pngdata', '')
        chain = request.form.get('inpchainp', '').strip()
        with Image(blob=str(svg_data), format="SVG") as img:
            png = img.make_blob("png")
            r = Response(png, mimetype='image/png')
            r.headers.add('Content-Disposition', 'attachment',
                          filename='A3D_'+jid+'_chain_'+chain+'.png')
            return r
