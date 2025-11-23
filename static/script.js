// static/script.js

document.addEventListener('DOMContentLoaded', function() {
    const chatContainer = document.getElementById('chat-container');
    const messageInput = document.getElementById('message-input');
    const sendButton = document.getElementById('send-button');
    const fileListContainer = document.getElementById('file-list-container');
    const filePathInput = document.getElementById('file-path-input');
    const fileContentContainer = document.getElementById('file-content-container');

    let currentFilePath = '';

    // Функция для безопасного экранирования HTML
    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    // Функция для отображения сообщений
    function addMessage(text, sender) {
        const messageDiv = document.createElement('div');
        messageDiv.classList.add('message');

        if (sender === 'user') {
            messageDiv.classList.add('user-message');
            messageDiv.textContent = `Вы: ${text}`;
        } else {
            messageDiv.classList.add('bot-message');
            // Безопасное отображение текста с сохранением форматирования
            const escapedText = escapeHtml(text);
            messageDiv.innerHTML = `Бот: ${escapedText}`;
        }

        chatContainer.appendChild(messageDiv);
        chatContainer.scrollTop = chatContainer.scrollHeight;
    }

    // Функция для отправки сообщений
    async function sendMessage() {
        const message = messageInput.value.trim();
        if (!message) return;

        addMessage(message, 'user');
        messageInput.value = '';
        messageInput.focus();

        try {
            const response = await fetch('/send_message', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-Requested-With': 'XMLHttpRequest'
                },
                body: JSON.stringify({ message: message })
            });

            if (!response.ok) {
                throw new Error(`Ошибка HTTP: ${response.status}`);
            }

            const data = await response.json();

            if (data.error) {
                addMessage(`Ошибка: ${data.error}`, 'bot');
            } else {
                addMessage(data.response, 'bot');

                // Обработка специальных команд
                handleSpecialCommands(message, data.response);
            }
        } catch (error) {
            console.error('Error sending message:', error);
            addMessage(`Ошибка при отправке запроса: ${error.message}`, 'bot');
        }
    }

    // Обработка специальных команд
    function handleSpecialCommands(userMessage, botResponse) {
        const lowerMessage = userMessage.toLowerCase();

        if (lowerMessage.includes('список файлов')) {
            updateFileList(botResponse);
        } else if (lowerMessage.startsWith('прочитай') && currentFilePath) {
            updateFileContent(botResponse, currentFilePath);
        } else if (currentFilePath && !botResponse.startsWith('Ошибка') &&
                  !botResponse.startsWith('Файл')) {
            // Предполагаем, что это содержимое файла
            updateFileContent(botResponse, currentFilePath);
        }
    }

    // Обновление списка файлов
    function updateFileList(content) {
        fileListContainer.textContent = content;
    }

    // Обновление содержимого файла
    function updateFileContent(content, filePath) {
        fileContentContainer.innerHTML = '';

        const textarea = document.createElement('textarea');
        textarea.value = content;
        textarea.placeholder = `Содержимое файла: ${filePath}`;

        fileContentContainer.appendChild(textarea);
    }

    // Отправка быстрой команды
    function sendCommand(cmd) {
        messageInput.value = cmd;
        sendMessage();
    }

    // Чтение файла
    function readFile() {
        const filePath = filePathInput.value.trim();
        if (!filePath) {
            addMessage('Пожалуйста, введите путь к файлу.', 'bot');
            return;
        }

        // Базовая валидация пути
        if (filePath.includes('..') || filePath.includes('~')) {
            addMessage('Некорректный путь к файлу.', 'bot');
            return;
        }

        currentFilePath = filePath;
        sendCommand(`Прочитай ${filePath}`);
    }

    // Сохранение файла
    function saveFile() {
        if (!currentFilePath) {
            addMessage('Сначала прочитайте файл.', 'bot');
            return;
        }

        const textarea = fileContentContainer.querySelector('textarea');
        if (!textarea) {
            addMessage('Нет содержимого для сохранения.', 'bot');
            return;
        }

        const content = textarea.value;
        if (!content.trim()) {
            addMessage('Содержимое файла пустое.', 'bot');
            return;
        }

        const command = `Запиши в ${currentFilePath}\n${content}`;
        sendCommand(command);
    }

    // Глобальные функции для кнопок HTML
    window.sendCommand = sendCommand;
    window.readFile = readFile;
    window.saveFile = saveFile;

    // Обработчики событий
    sendButton.addEventListener('click', sendMessage);

    messageInput.addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            sendMessage();
        }
    });

    // Фокус на поле ввода при загрузке
    messageInput.focus();

    // Приветственное сообщение
    setTimeout(() => {
        addMessage('Добро пожаловать в AGI Integrator Dashboard! Введите команду или воспользуйтесь кнопками выше.', 'bot');
    }, 500);
});
