# web_app.py
from flask import Flask, render_template, request, jsonify, send_from_directory
from agi_integrator import process_command  # Импортируем функцию из нашего модуля

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/static/<path:filename>')
def serve_static(filename):
    return send_from_directory('static', filename)

@app.route('/send_message', methods=['POST'])
def send_message():
    user_message = request.json.get('message', '')
    if not user_message:
        return jsonify({'error': 'Пустое сообщение'}), 400

    # Обработка команды
    response_text = process_command(user_message)

    return jsonify({'response': response_text})

if __name__ == '__main__':
    # Запускаем сервер на localhost:5000
    app.run(debug=True, host='127.0.0.1', port=5000)
