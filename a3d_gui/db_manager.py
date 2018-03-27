#!/usr/bin/env python
# -*- coding: utf-8 -*-

import sqlite3
from wtforms.validators import ValidationError
from flask import Response, request, flash, redirect, url_for
from a3d_gui import app
from utils import query_db, status_color, sort_dict
from job_handling import delete_files
"""
Module intended for simple database operations for the Aggrescan3D standalone app
"""


def create_new_database(new_database):
    """Create an empty database that follows this apps schema"""
    try:
        conn = sqlite3.connect(new_database)
        c = conn.cursor()
        c.execute('''CREATE TABLE user_queue (id INTEGER PRIMARY KEY, jid TEXT,
                     status TEXT DEFAULT 'pending', project_name TEXT, working_dir TEXT,
                     started DATETIME DEFAULT CURRENT_TIMESTAMP, pid INTEGER)''')
        c.execute('''CREATE TABLE project_details (jid TEXT, chains TEXT,
                     chain_sequence TEXT, chain_numbering TEXT, dynamic INTEGER, mutate INTEGER, 
                     distance INTEGER, mutation TEXT, foldx INTEGER, mutt_energy_diff REAL)''')
        conn.commit()
        conn.close()
    except sqlite3.Error as e:
        raise ValidationError("An error occurred while trying to create a database: %s" % e)
    finally:
        conn.close()


def switch_to_new_database():
    """Change program's config to use a different database"""
    pass


@app.route('/_delete_job/<jid>', methods=['GET'])
def delete_job(jid):
    """Delete a job from current database"""
    try:
        query_db("DELETE FROM user_queue WHERE jid=?", [jid], insert=True)
        query_db("DELETE FROM project_details WHERE jid=?", [jid], insert=True)
        flash("Job %s deleted. No files were deleted." % jid, "info")
        return url_for('index_page')
    except sqlite3.Error:
        return Response("", status=400, content_type="text/plain")


@app.route('/_hard_delete_job/<jid>', methods=['GET'])
def hard_delete_job(jid):
    delete_files(jid)
    return Response("AAAA",status=400,content_type="plain/text")
    """Delete a job from current database as well as the files from the computer"""
    flash("Job %s deleted" % jid, "alert")
    return url_for('index_page')


def add_job_to_db():
    """Using a config file add a job to active database"""
    pass


@app.route('/_change_status/<jid>', methods=['POST'])
def change_job_status(jid):
    """Manually update a job status in case user wishes to do so"""
    new_status = request.data
    try:
        query_db("UPDATE user_queue SET status=? WHERE jid=?", [new_status, jid], insert=True)
        return Response("Query OK. Status changed to %s" % new_status, status=200, content_type="text/plain")
    except sqlite3.Error as e:
        return Response("Query failed! Error: %s" % str(e), status=400, content_type="text/plain")


