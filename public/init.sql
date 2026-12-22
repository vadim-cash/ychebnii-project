-- Таблица универсального каталога техники
CREATE TABLE IF NOT EXISTS Equipment (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    board_number TEXT NOT NULL UNIQUE,          -- Бортовой номер (например, "Квадро-01")
    name TEXT NOT NULL,                         -- Модель: "Stels Leopard 600"
    type TEXT NOT NULL,                         -- Квадроцикл, Снегоход, Велосипед
    reg_number TEXT,                            -- Номер рамы или гос. номер
    status TEXT NOT NULL DEFAULT 'active',      -- active, maintenance, archived
    last_service_date TEXT,                     -- Дата последнего ТО 
    current_hours REAL DEFAULT 0.0,             -- Текущие моточасы
    next_service_hours REAL DEFAULT 50.0        -- Моточасы до следующего ТО
);
-- Наполнение таблицы Equipment тестовыми данными 
INSERT INTO Equipment (
board_number, name, type, reg_number, status, current_hours, next_service_hours)
VALUES 
('Квадро-01', 'Stels Leopard 600', 'ATV', 'VIN11111111111111', 'active', 12.5, 50.0),
('Квадро-02', 'Stels Leopard 600', 'ATV', 'VIN22222222222222', 'active', 48.0, 50.0),
('Квадро-03', 'Yamaha Viking 700', 'ATV', 'VIN33333333333333', 'maintenance', 55.2, 50.0);
-- Таблица динамических и простых тарифов
CREATE TABLE IF NOT EXISTS Tariffs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    equipment_type TEXT NOT NULL,               -- Для какого типа техники (Болотоход, Снегоход, Квадроцикл)
    route_name TEXT NOT NULL,                   -- Название маршрута ("Пробный", "Таёжный", "Основной")
    base_price REAL NOT NULL,                   -- Базовая цена (Дядя просто впишет сюда 6500 или 500)
    
    -- Дополнительные условия (по умолчанию пустые - NULL)
    time_of_day TEXT DEFAULT NULL,              -- Время суток: NULL (всегда), 'day' (день), 'night' (ночь + наценка)
    weather_condition TEXT DEFAULT NULL,        -- Погода: NULL (любая), 'rain' (дождь/грязь), 'snowstorm' (буран)
    is_weekend INTEGER DEFAULT 0                -- Выходной: 0 (нет, цена базовая), 1 (да, наценка за выходной)
);
-- Забиваем тарифы болотохода 
INSERT INTO Tariffs (equipment_type, route_name, base_price)
VALUES 
('Болотоход', 'Пробный', 500.0),
('Болотоход', 'Основной', 6500.0),
('Снегоход', 'Стандартный', 5000.0); -- Для снегохода цена одна, без условий
-- Таблица бронирований со связями (Внешними ключами)
CREATE TABLE IF NOT EXISTS Bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    client_name TEXT NOT NULL,
    client_phone TEXT NOT NULL,
    equipment_id INTEGER NOT NULL,               -- ID квадроцикла из таблицы Equipment
    tariff_id INTEGER NOT NULL,                  -- ID тарифа из таблицы Tariffs
    booking_start TEXT NOT NULL,                 -- Время старта 
    booking_end TEXT NOT NULL,                   -- Время финиша
    status TEXT NOT NULL DEFAULT 'pending',
    is_synced INTEGER DEFAULT 0,
    
    --  "функции выбора" - жесткие связи между таблицами:
    FOREIGN KEY (equipment_id) REFERENCES Equipment(id),
    FOREIGN KEY (tariff_id) REFERENCES Tariffs(id)
);
-- 3. Таблица бронирований
CREATE TABLE IF NOT EXISTS Bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    client_name TEXT NOT NULL,
    client_phone TEXT NOT NULL,
    equipment_id INTEGER NOT NULL,               -- Какой квадроцикл/болотоход забронирован
    tariff_id INTEGER NOT NULL,                  -- По какому тарифу
    booking_start TEXT NOT NULL,                 -- Время старта 
    booking_end TEXT NOT NULL,                   -- Время окончания
    status TEXT NOT NULL DEFAULT 'pending',      
    is_synced INTEGER DEFAULT 0,                 
    FOREIGN KEY (equipment_id) REFERENCES Equipment(id),
    FOREIGN KEY (tariff_id) REFERENCES Tariffs(id)
);

-- 4. Журнал технического обслуживания (ТО)
CREATE TABLE IF NOT EXISTS MaintenanceLog (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    equipment_id INTEGER NOT NULL,               -- Какую технику обслуживали
    work_description TEXT NOT NULL,              -- Что сделано 
    cost REAL DEFAULT 0.0,                       -- Стоимость ремонта
    date TEXT NOT NULL,                          -- Дата проведения (YYYY-MM-DD)
    FOREIGN KEY (equipment_id) REFERENCES Equipment(id) ON DELETE CASCADE
);

