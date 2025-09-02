from flask import Flask, render_template, request, jsonify
from flask_socketio import SocketIO, emit
import multiprocessing

import task     # подключение файла task.py

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret!'    # строка необходимая для работы flask_socketio
socketio = SocketIO(app, cors_allowed_origins="*")  # инициализация flask_socketio

queue = multiprocessing.Queue()
pygame_process = None


@app.route("/")
@app.route('/home')
def index():
    return render_template('index.html')


@socketio.on('connect')
def connect_handler():
# функция отправляет начальные данные пользователю
    print('Client connected')
    socketio.emit('game_data', get_game_data_from_queue(), namespace='/')


@app.route("/set_goal", methods=["POST"])  
def set_goal():
# функция для установки цели
    data = request.get_json()
    x, y = int(data['x']), int(data['y'])
    queue.put({'type': 'set_goal', 'x': x, 'y': y})
    emit('game_data', get_game_data_from_queue())
    return jsonify(success=True)


@app.route("/reset_map", methods=["POST"])
def reset_map():
# функция для перегенерации карты
    queue.put({'type': 'reset_map'})
    emit('game_data', get_game_data_from_queue())
    return jsonify(success=True)


@app.route("/control", methods=["POST"])
def control():
# функция для режима 'паузы' и режима 'старт'
    data = request.get_json()
    cmd = data['command']
    queue.put({'type': 'control', 'command': cmd})
    emit('game_data', get_game_data_from_queue())
    return jsonify(success=True)

def get_game_data_from_queue():
# функция для получения информации от pygame
    if not queue.empty():
        try:
            game_data = queue.get(timeout=0.1)
            return game_data
        except Exception as e:
            print(f"Error getting data from queue: {e}")
            return {'type': 'empty'}

    return {'type': 'empty'}

def send_game_data():
# функция для отправки данных
    while True:
        game_data = get_game_data_from_queue()
        if game_data: 
            socketio.emit('game_data', game_data, namespace='/')
        socketio.sleep(0.1)

if __name__ == "__main__":
    pygame_process = multiprocessing.Process(target=task.run_pygame, args=(queue,))
    pygame_process.start()
    socketio.start_background_task(send_game_data)  # отправка данных в фоновом режиме
    socketio.run(app, debug=True, allow_unsafe_werkzeug=True, use_reloader=False)   # запуск flask и socketio
    # allow_unsafe_werkzeug=True нужен из-за проблем с авто-перезагрузкой в режиме отладки
