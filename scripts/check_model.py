import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))
from app import Attendance, db
print([c.name for c in Attendance.__table__.columns])
print('Mapped attribute attendance_date -> column:', Attendance.__table__.c.get('date'))
