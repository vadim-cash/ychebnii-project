const express = require('express');
const sqlite3 = require('sqlite3').verbose();
const path = require('path');

const app = express();
const PORT = 3000;

// Настройка обработки данных формы и JSON
app.use(express.urlencoded({ extended: true }));
app.use(express.json());
app.use(express.static('public')); // Раздача фронтенда из папки public

// Инициализация базы данных сайта
const db = new sqlite3.Database('./server_crm.db', (err) => {
    if (err) console.error('Ошибка БД сайта:', err.message);
    else console.log('Облачная база данных сайта (server_crm.db) подключена.');
});

// 🛠️ Создание таблицы онлайн-заявок (Только сбор контактных данных)
db.run(`CREATE TABLE IF NOT EXISTS OnlineBookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    client_name TEXT NOT NULL,
    client_phone TEXT NOT NULL,
    equipment_type TEXT NOT NULL,  -- Что хотят забронировать (Квадроцикл/Снегоход)
    route_name TEXT NOT NULL,      -- Какой маршрут выбрали (Сарлыки, Утюя и т.д.)
    date_time TEXT NOT NULL,       -- Желаемая дата и время поездки
    status TEXT DEFAULT 'new'      -- Статус: 'new' (новая), 'processed' (обработана)
)`);

// ==========================================
// 📅 ЭНДПОИНТ ОТПРАВКИ ЗАЯВКИ С САЙТА (Прямой сбор данных)
// ==========================================
app.post('/api/book', (req, res) => {
    const { name, phone, eqType, route, dateTime } = req.body;
    
    // Проверяем, что клиент заполнил имя и телефон
    if (!name || !phone || !eqType || !route || !dateTime) {
        return res.status(400).json({ error: 'Пожалуйста, заполните все поля заявки!' });
    }
    
    const sql = `INSERT INTO OnlineBookings (client_name, client_phone, equipment_type, route_name, date_time) VALUES (?, ?, ?, ?, ?)`;
    db.run(sql, [name, phone, eqType, route, dateTime], function(err) {
        if (err) return res.status(500).json({ error: 'Ошибка базы данных при сохранении заявки.' });
        res.json({ success: true, message: 'Заявка успешно отправлена! Мы свяжемся с вами в ближайшее время.' });
    });
});

// ==========================================
// 👑 ЭНДПОИНТ ДЛЯ АДМИНИСТРАТОРА
// ==========================================
app.get('/api/admin/bookings', (req, res) => {
    db.all(`SELECT * FROM OnlineBookings ORDER BY id DESC`, [], (err, rows) => {
        if (err) return res.status(500).json({ error: 'Ошибка получения списка заявки.' });
        res.json(rows); // Отправляем список всех чистых заявок в таблицу 
    });
});

// Запуск сервера
app.listen(PORT, () => {
    console.log(`==================================================`);
    console.log(` СЕРВЕР ЗАПУЩЕН НА ПОРТУ ${PORT}`);
    console.log(` Локальный адрес сайта: http://localhost:${PORT}`);
    console.log(`==================================================`);
});
