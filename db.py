"""
Database utilities and connection management
"""
from flask_sqlalchemy import SQLAlchemy
from contextlib import contextmanager
import logging

logger = logging.getLogger(__name__)

db = SQLAlchemy()


def init_db(app):
    """Initialize database with app"""
    db.init_app(app)
    
    with app.app_context():
        # Create all tables
        db.create_all()
        logger.info("Database tables created successfully")


@contextmanager
def get_db_session():
    """Context manager for database sessions"""
    try:
        yield db.session
    except Exception as e:
        logger.error(f"Database error: {e}")
        db.session.rollback()
        raise
    finally:
        db.session.close()


def commit_db(session=None):
    """Commit database changes"""
    try:
        if session:
            session.commit()
        else:
            db.session.commit()
        return True
    except Exception as e:
        logger.error(f"Commit error: {e}")
        if session:
            session.rollback()
        else:
            db.session.rollback()
        raise


def rollback_db(session=None):
    """Rollback database changes"""
    try:
        if session:
            session.rollback()
        else:
            db.session.rollback()
    except Exception as e:
        logger.error(f"Rollback error: {e}")


def execute_raw_query(sql, params=None):
    """Execute raw SQL query"""
    try:
        result = db.session.execute(db.text(sql), params or {})
        db.session.commit()
        return result
    except Exception as e:
        logger.error(f"Query execution error: {e}")
        db.session.rollback()
        raise
