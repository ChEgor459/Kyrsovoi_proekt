from database.connection import engine
from database.base import Base

from models.user import User, Role
from models.client import Client
from models.project import Project
from models.appointment import Appointment
from models.session import TattooSession
from models.sketch import Sketch
from models.photo import Photo
from models.payment import Payment
from models.audit_log import AuditLog
from models.backup import Backup


def create_tables():
    Base.metadata.create_all(bind=engine)
    print("Таблицы успешно созданы!")


if __name__ == "__main__":
    create_tables()