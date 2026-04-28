from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from werkzeug.security import generate_password_hash, check_password_hash
import random
import os
from datetime import datetime

app = Flask(__name__)
CORS(app)

basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'drift_bottle.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['JWT_SECRET_KEY'] = 'drift_bottle_secret_key_2024'

db = SQLAlchemy(app)
jwt = JWTManager(app)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Bottle(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    is_available = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    picked_at = db.Column(db.DateTime, nullable=True)
    picked_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)


@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    if not username or not password:
        return jsonify({'message': '用户名和密码不能为空'}), 400

    if User.query.filter_by(username=username).first():
        return jsonify({'message': '用户名已存在'}), 400

    user = User(
        username=username,
        password_hash=generate_password_hash(password)
    )
    db.session.add(user)
    db.session.commit()

    return jsonify({'message': '注册成功'}), 201


@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    user = User.query.filter_by(username=username).first()

    if not user or not check_password_hash(user.password_hash, password):
        return jsonify({'message': '用户名或密码错误'}), 401

    access_token = create_access_token(identity={'id': user.id, 'username': username})
    return jsonify({'access_token': access_token, 'username': username}), 200


@app.route('/api/throw', methods=['POST'])
@jwt_required()
def throw_bottle():
    current_user = get_jwt_identity()
    data = request.get_json()
    content = data.get('content')

    if not content or not content.strip():
        return jsonify({'message': '漂流瓶内容不能为空'}), 400

    bottle = Bottle(
        content=content.strip(),
        user_id=current_user['id']
    )
    db.session.add(bottle)
    db.session.commit()

    return jsonify({'message': '漂流瓶已扔出', 'bottle_id': bottle.id}), 201


@app.route('/api/fish', methods=['GET'])
@jwt_required()
def fish_bottle():
    current_user = get_jwt_identity()

    if random.random() < 0.5:
        return jsonify({'message': '很遗憾，打捞失败了，再试一次吧！', 'success': False}), 200

    available_bottles = Bottle.query.filter_by(
        is_available=True
    ).filter(Bottle.user_id != current_user['id']).all()

    if not available_bottles:
        return jsonify({'message': '海里暂时没有漂流瓶，再等等吧！', 'success': False}), 200

    bottle = random.choice(available_bottles)
    bottle.is_available = False
    bottle.picked_at = datetime.utcnow()
    bottle.picked_by = current_user['id']
    db.session.commit()

    return jsonify({
        'message': '恭喜你，打捞成功！',
        'success': True,
        'bottle': {
            'id': bottle.id,
            'content': bottle.content,
            'created_at': bottle.created_at.strftime('%Y-%m-%d %H:%M')
        }
    }), 200


@app.route('/api/stats', methods=['GET'])
@jwt_required()
def get_stats():
    current_user = get_jwt_identity()

    thrown_count = Bottle.query.filter_by(user_id=current_user['id']).count()
    picked_count = Bottle.query.filter_by(picked_by=current_user['id']).count()
    available_count = Bottle.query.filter_by(is_available=True).count()

    return jsonify({
        'thrown': thrown_count,
        'picked': picked_count,
        'available': available_count
    }), 200


with app.app_context():
    db.create_all()

if __name__ == '__main__':
    app.run(debug=True, port=5000)
