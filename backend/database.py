from flask_sqlalchemy import SQLAlchemy

# --- Explanation for Beginners ---
# What is this file?
# This file sets up our database connection using a library called SQLAlchemy.
#
# What is SQLAlchemy?
# Think of SQLAlchemy as a "translator" between our Python code and the database. Instead of writing
# raw SQL queries, we can work with Python objects, and SQLAlchemy handles the translation. This is
# called an Object-Relational Mapper (ORM). It makes our code cleaner, safer, and more readable.
#
# We are creating a single `db` object here. Our main Flask application (`app.py`) will
# initialize this object with our specific database settings. Other parts of our application
# can then import this `db` object to interact with the database.

db = SQLAlchemy()
