from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import joinedload
from sqlalchemy.pool import NullPool
from datetime import datetime, date
from functools import wraps
import hashlib
import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

ROOM_COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#06b6d4', '#ec4899', '#84cc16']

app = Flask(
    __name__,
    template_folder=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'templates'),
)
app.secret_key = os.environ.get('SECRET_KEY', 'dev_secret_change_me_in_production')

_db_url = os.environ.get(
    'DATABASE_URL',
    'sqlite:///' + os.path.join(os.path.dirname(os.path.abspath(__file__)), 'reservation.db'),
)
# Render/Railway 등 오래된 postgres:// URL 수정
if _db_url.startswith('postgres://'):
    _db_url = _db_url.replace('postgres://', 'postgresql://', 1)

app.config['SQLALCHEMY_DATABASE_URI'] = _db_url
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
# Serverless 환경에서는 연결 풀 비활성화
if not _db_url.startswith('sqlite'):
    app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
        'poolclass': NullPool,
        'pool_pre_ping': True,
    }

db = SQLAlchemy(app)


# ── Models ──────────────────────────────────────────────────────────────────

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='user')
    reservations = db.relationship('Reservation', backref='user', lazy='dynamic')


class Room(db.Model):
    __tablename__ = 'rooms'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    capacity = db.Column(db.Integer, default=0)
    description = db.Column(db.Text, default='')
    active = db.Column(db.Boolean, default=True)
    reservations = db.relationship('Reservation', backref='room', lazy='dynamic')


class Reservation(db.Model):
    __tablename__ = 'reservations'
    id = db.Column(db.Integer, primary_key=True)
    room_id = db.Column(db.Integer, db.ForeignKey('rooms.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    note = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.now)
    status = db.Column(db.String(20), default='confirmed')


# ── Jinja2 filters ──────────────────────────────────────────────────────────

@app.template_filter('date_fmt')
def date_fmt(dt):
    return dt.strftime('%Y-%m-%d') if dt else ''

@app.template_filter('time_fmt')
def time_fmt(dt):
    return dt.strftime('%H:%M') if dt else ''


# ── DB init ─────────────────────────────────────────────────────────────────

def init_db():
    with app.app_context():
        db.create_all()
        if not User.query.filter_by(username='admin').first():
            db.session.add(User(
                username='admin', password=_hash('admin123'),
                name='관리자', role='admin',
            ))
        if not User.query.filter_by(username='psk').first():
            db.session.add(User(
                username='psk', password=_hash('psk1234'),
                name='박선근', role='admin',
            ))
        if Room.query.count() == 0:
            for name, cap, desc in [
                ('교육장 A', 30, '프로젝터, 화이트보드, 빔프로젝터 구비'),
                ('교육장 B', 20, '소규모 교육 전용'),
                ('세미나실', 15, '회의 및 세미나용'),
                ('컴퓨터실', 25, '개인 PC 25대 구비'),
            ]:
                db.session.add(Room(name=name, capacity=cap, description=desc))
        db.session.commit()


def _hash(pw):
    return hashlib.sha256(pw.encode('utf-8')).hexdigest()


# ── Decorators ──────────────────────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('로그인이 필요합니다.', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        if session.get('role') != 'admin':
            flash('관리자 권한이 필요합니다.', 'error')
            return redirect(url_for('calendar_view'))
        return f(*args, **kwargs)
    return decorated


# ── Routes ──────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    return redirect(url_for('login') if 'user_id' not in session else url_for('calendar_view'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('calendar_view'))
    if request.method == 'POST':
        u = User.query.filter_by(
            username=request.form.get('username', '').strip(),
            password=_hash(request.form.get('password', '')),
        ).first()
        if u:
            session.update({'user_id': u.id, 'username': u.username, 'name': u.name, 'role': u.role})
            flash(f'{u.name}님, 환영합니다!', 'success')
            return redirect(url_for('calendar_view'))
        flash('아이디 또는 비밀번호를 확인해주세요.', 'error')
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        name = request.form.get('name', '').strip()
        if not all([username, password, name]):
            flash('모든 항목을 입력해주세요.', 'error')
        elif len(password) < 4:
            flash('비밀번호는 4자 이상이어야 합니다.', 'error')
        elif User.query.filter_by(username=username).first():
            flash('이미 사용 중인 아이디입니다.', 'error')
        else:
            db.session.add(User(username=username, password=_hash(password), name=name))
            db.session.commit()
            flash('회원가입이 완료되었습니다.', 'success')
            return redirect(url_for('login'))
    return render_template('register.html')


@app.route('/calendar')
@login_required
def calendar_view():
    rooms = Room.query.filter_by(active=True).order_by(Room.name).all()
    return render_template('calendar.html', rooms=rooms)


@app.route('/reserve', methods=['GET', 'POST'])
@login_required
def reserve():
    rooms = Room.query.filter_by(active=True).order_by(Room.name).all()

    if request.method == 'POST':
        room_id = request.form.get('room_id', type=int)
        title = request.form.get('title', '').strip()
        date_val = request.form.get('date', '')
        start_hour = request.form.get('start_hour', '')
        end_hour = request.form.get('end_hour', '')
        note = request.form.get('note', '').strip()

        errors = []
        if not all([room_id, title, date_val, start_hour, end_hour]):
            errors.append('모든 필수 항목을 입력해주세요.')
        elif start_hour >= end_hour:
            errors.append('종료 시간은 시작 시간보다 늦어야 합니다.')
        elif date_val < date.today().isoformat():
            errors.append('과거 날짜로는 예약할 수 없습니다.')

        if not errors:
            start_dt = datetime.strptime(f'{date_val} {start_hour}', '%Y-%m-%d %H:%M')
            end_dt = datetime.strptime(f'{date_val} {end_hour}', '%Y-%m-%d %H:%M')

            conflict = Reservation.query.options(joinedload(Reservation.user)).filter(
                Reservation.room_id == room_id,
                Reservation.status == 'confirmed',
                Reservation.end_time > start_dt,
                Reservation.start_time < end_dt,
            ).first()

            if conflict:
                errors.append(
                    f'해당 시간대에 이미 예약이 있습니다. '
                    f'({conflict.start_time.strftime("%H:%M")}~{conflict.end_time.strftime("%H:%M")}, '
                    f'예약자: {conflict.user.name})'
                )
            else:
                db.session.add(Reservation(
                    room_id=room_id, user_id=session['user_id'],
                    title=title, start_time=start_dt, end_time=end_dt, note=note,
                ))
                db.session.commit()
                flash('예약이 완료되었습니다.', 'success')
                return redirect(url_for('calendar_view'))

        for e in errors:
            flash(e, 'error')

    hours = [f'{h:02d}:00' for h in range(8, 23)]
    return render_template('reserve.html', rooms=rooms, hours=hours, today=date.today().isoformat())


@app.route('/reservations')
@login_required
def my_reservations():
    now = datetime.now()
    q = Reservation.query.options(joinedload(Reservation.room), joinedload(Reservation.user))
    if session['role'] != 'admin':
        q = q.filter(Reservation.user_id == session['user_id'])
    all_res = q.order_by(Reservation.start_time.desc()).all()
    upcoming = [r for r in all_res if r.start_time >= now and r.status == 'confirmed']
    past = [r for r in all_res if r.start_time < now or r.status != 'confirmed']
    return render_template('my_reservations.html', upcoming=upcoming, past=past)


@app.route('/cancel/<int:rid>')
@login_required
def cancel_reservation(rid):
    r = db.session.get(Reservation, rid)
    if r and (session['role'] == 'admin' or r.user_id == session['user_id']):
        r.status = 'cancelled'
        db.session.commit()
        flash('예약이 취소되었습니다.', 'success')
    elif r:
        flash('권한이 없습니다.', 'error')
    return redirect(url_for('my_reservations'))


@app.route('/admin')
@admin_required
def admin():
    rooms = Room.query.order_by(Room.name).all()
    users = User.query.order_by(User.role.desc(), User.name).all()
    now = datetime.now()
    stats = {
        'total': Reservation.query.count(),
        'upcoming': Reservation.query.filter(
            Reservation.status == 'confirmed', Reservation.start_time >= now
        ).count(),
        'cancelled': Reservation.query.filter_by(status='cancelled').count(),
    }
    return render_template('admin.html', rooms=rooms, users=users, stats=stats)


@app.route('/admin/room/add', methods=['POST'])
@admin_required
def add_room():
    name = request.form.get('name', '').strip()
    if not name:
        flash('교육장 이름을 입력해주세요.', 'error')
    else:
        db.session.add(Room(
            name=name,
            capacity=request.form.get('capacity', 0, type=int),
            description=request.form.get('description', '').strip(),
        ))
        db.session.commit()
        flash(f'교육장 "{name}"이(가) 추가되었습니다.', 'success')
    return redirect(url_for('admin'))


@app.route('/admin/room/edit/<int:rid>', methods=['POST'])
@admin_required
def edit_room(rid):
    room = db.session.get(Room, rid)
    if room:
        name = request.form.get('name', '').strip()
        if name:
            room.name = name
            room.capacity = request.form.get('capacity', 0, type=int)
            room.description = request.form.get('description', '').strip()
            db.session.commit()
            flash(f'교육장 정보가 수정되었습니다.', 'success')
        else:
            flash('교육장 이름을 입력해주세요.', 'error')
    return redirect(url_for('admin'))


@app.route('/admin/room/toggle/<int:rid>')
@admin_required
def toggle_room(rid):
    room = db.session.get(Room, rid)
    if room:
        room.active = not room.active
        db.session.commit()
        flash(f'"{room.name}"이(가) {"활성화" if room.active else "비활성화"}되었습니다.', 'success')
    return redirect(url_for('admin'))


@app.route('/admin/room/delete/<int:rid>', methods=['POST'])
@admin_required
def delete_room(rid):
    room = db.session.get(Room, rid)
    if not room:
        return redirect(url_for('admin'))
    upcoming = Reservation.query.filter(
        Reservation.room_id == rid,
        Reservation.status == 'confirmed',
        Reservation.start_time >= datetime.now(),
    ).count()
    if upcoming > 0:
        flash(f'"{room.name}"에 예정된 예약 {upcoming}건이 있어 삭제할 수 없습니다. 먼저 예약을 취소해주세요.', 'error')
    else:
        Reservation.query.filter_by(room_id=rid).delete()
        db.session.delete(room)
        db.session.commit()
        flash(f'교육장 "{room.name}"이(가) 삭제되었습니다.', 'success')
    return redirect(url_for('admin'))


@app.route('/admin/user/role/<int:uid>', methods=['POST'])
@admin_required
def change_role(uid):
    if uid == session['user_id']:
        flash('본인의 권한은 변경할 수 없습니다.', 'error')
        return redirect(url_for('admin'))
    user = db.session.get(User, uid)
    if user:
        role = request.form.get('role', 'user')
        user.role = role if role in ('admin', 'user') else 'user'
        db.session.commit()
        flash('권한이 변경되었습니다.', 'success')
    return redirect(url_for('admin'))


@app.route('/admin/user/delete/<int:uid>', methods=['POST'])
@admin_required
def delete_user(uid):
    if uid == session['user_id']:
        flash('본인 계정은 삭제할 수 없습니다.', 'error')
        return redirect(url_for('admin'))
    user = db.session.get(User, uid)
    if user:
        Reservation.query.filter_by(user_id=uid).delete()
        db.session.delete(user)
        db.session.commit()
        flash(f'"{user.name}" 계정이 삭제되었습니다.', 'success')
    return redirect(url_for('admin'))


@app.route('/batch', methods=['GET', 'POST'])
@login_required
def batch_reserve():
    rooms = Room.query.filter_by(active=True).order_by(Room.name).all()

    if request.method == 'POST':
        room_id = request.form.get('room_id', type=int)
        title = request.form.get('title', '').strip()
        start_hour = request.form.get('start_hour', '')
        end_hour = request.form.get('end_hour', '')
        date_from = request.form.get('date_from', '')
        date_to = request.form.get('date_to', '')
        weekdays = request.form.getlist('weekdays')
        weekdays = [int(d) for d in weekdays]
        note = request.form.get('note', '').strip()

        errors = []
        if not all([room_id, title, start_hour, end_hour, date_from, date_to]):
            errors.append('모든 필수 항목을 입력해주세요.')
        elif start_hour >= end_hour:
            errors.append('종료 시간은 시작 시간보다 늦어야 합니다.')
        elif not weekdays:
            errors.append('요일을 하나 이상 선택해주세요.')

        if not errors:
            from datetime import date as date_type, timedelta, time as time_type
            try:
                d_from = date_type.fromisoformat(date_from)
                d_to = date_type.fromisoformat(date_to)
            except ValueError:
                errors.append('날짜 형식이 올바르지 않습니다.')

            if not errors:
                if d_from > d_to:
                    errors.append('종료 날짜는 시작 날짜 이후여야 합니다.')
                elif (d_to - d_from).days > 365:
                    errors.append('기간은 최대 1년까지 설정할 수 있습니다.')

        if not errors:
            target_dates = []
            current = d_from
            while current <= d_to:
                if current.weekday() in weekdays:
                    target_dates.append(current)
                current += timedelta(days=1)

            if not target_dates:
                errors.append('선택한 조건에 해당하는 날짜가 없습니다.')
            else:
                sh = datetime.strptime(start_hour, '%H:%M').time()
                eh = datetime.strptime(end_hour, '%H:%M').time()
                success, skipped = 0, []

                for d in target_dates:
                    start_dt = datetime.combine(d, sh)
                    end_dt = datetime.combine(d, eh)
                    conflict = Reservation.query.filter(
                        Reservation.room_id == room_id,
                        Reservation.status == 'confirmed',
                        Reservation.end_time > start_dt,
                        Reservation.start_time < end_dt,
                    ).first()
                    if conflict:
                        skipped.append(d.strftime('%m/%d'))
                    else:
                        db.session.add(Reservation(
                            room_id=room_id, user_id=session['user_id'],
                            title=title, start_time=start_dt, end_time=end_dt, note=note,
                        ))
                        success += 1

                db.session.commit()
                msg = f'{success}건 등록 완료.'
                if skipped:
                    msg += f'  중복 건너뜀: {", ".join(skipped)} ({len(skipped)}건)'
                flash(msg, 'success')
                return redirect(url_for('calendar_view'))

        for e in errors:
            flash(e, 'error')

    hours = [f'{h:02d}:00' for h in range(8, 23)]
    return render_template('batch_reserve.html', rooms=rooms, hours=hours, today=date.today().isoformat())


@app.route('/api/reservations')
@login_required
def api_reservations():
    raw_start = request.args.get('start', '')
    raw_end = request.args.get('end', '')
    start = datetime.fromisoformat(raw_start[:10]) if raw_start else datetime(2000, 1, 1)
    end = datetime.fromisoformat(raw_end[:10]) if raw_end else datetime(2099, 12, 31)

    rows = Reservation.query.options(
        joinedload(Reservation.room), joinedload(Reservation.user),
    ).filter(
        Reservation.status == 'confirmed',
        Reservation.start_time >= start,
        Reservation.start_time < end,
    ).all()

    return jsonify([{
        'id': r.id,
        'title': r.title,
        'start': r.start_time.isoformat(),
        'end': r.end_time.isoformat(),
        'backgroundColor': ROOM_COLORS[(r.room_id - 1) % len(ROOM_COLORS)],
        'borderColor': ROOM_COLORS[(r.room_id - 1) % len(ROOM_COLORS)],
        'textColor': '#ffffff',
        'extendedProps': {
            'room_name': r.room.name,
            'user_name': r.user.name,
            'note': r.note or '',
            'is_mine': r.user_id == session['user_id'],
        },
    } for r in rows])


if __name__ == '__main__':
    init_db()
    print('\n' + '=' * 50)
    print('교육장 예약 관리 시스템')
    print('URL: http://localhost:5000')
    print('관리자 계정: admin / admin123')
    print('=' * 50 + '\n')
    app.run(
        debug=os.environ.get('FLASK_DEBUG', 'false').lower() == 'true',
        host='0.0.0.0',
        port=int(os.environ.get('PORT', 5000)),
    )
