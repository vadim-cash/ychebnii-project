import sqlite3
import os
from datetime import datetime

DB_NAME = 'crm.db'

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def check_system():
    clear_screen()
    print("=== СИСТЕМА УПРАВЛЕНИЯ ПРОКАТОМ: СПИСОК ТЕХНИКИ ===")
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("SELECT id, board_number, name, type, status, current_hours FROM Equipment WHERE status != 'archived'")
        rows = cursor.fetchall()
        
        print(f"{'ID':<3} | {'Борт. №':<10} | {'Модель':<18} | {'Тип':<8} | {'Статус':<12} | {'Моточасы':<8}")
        print("-" * 75)
        
        for row in rows:
            print(f"{row[0]:<3} | {row[1]:<10} | {row[2]:<18} | {row[3]:<8} | {row[4]:<12} | {row[5]:<8}")
            
    except sqlite3.Error as e:
        print(f"Ошибка при работе с базой данных: {e}")
    finally:
        if conn: conn.close()
    input("\nНажмите Enter, чтобы вернуться в меню...")

def show_tariffs():
    clear_screen()
    print("=== СИСТЕМА УПРАВЛЕНИЯ ПРОКАТОМ: АКТУАЛЬНЫЕ ТАРИФЫ ===")
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("SELECT id, equipment_type, route_name, base_price, is_weekend FROM Tariffs")
        rows = cursor.fetchall()
        
        print(f"{'ID':<5} | {'Тип техники':<15} | {'Маршрут':<15} | {'Базовая цена':<12} | {'Выходной'}")
        print("-" * 65)
        
        for row in rows:
            weekend_str = "Да" if row[4] == 1 else "Нет"
            print(f"{row[0]:<5} | {row[1]:<15} | {row[2]:<15} | {row[3]:<12} руб. | {weekend_str}")
            
    except sqlite3.Error as e:
        print(f"Ошибка при работе с базой данных: {e}")
    finally:
        if conn: conn.close()
    input("\nНажмите Enter, чтобы вернуться в меню...")

def create_booking():
    clear_screen()
    print("=== СИСТЕМА УПРАВЛЕНИЯ ПРОКАТОМ: ОФОРМЛЕНИЕ АРЕНДЫ ===")
    
    client_name = input("Введите ФИО клиента: ").strip()
    client_phone = input("Введите телефон клиента: ").strip()
    
    try:
        equipment_id = int(input("Введите ID техники: "))
        tariff_id = int(input("Введите ID тарифа: "))
    except ValueError:
        print("\n[Ошибка]: ID должны быть числами!")
        input("\nНажмите Enter...")
        return

    print("\nВведите время в формате ГГГГ-ММ-ДД ЧЧ:ММ (Например: 2026-10-21 14:00)")
    start_str = input("Время СТАРТА: ").strip()
    end_str = input("Время ФИНИША: ").strip()
    
    try:
        dt_start = datetime.strptime(start_str, "%Y-%m-%d %H:%M")
        dt_end = datetime.strptime(end_str, "%Y-%m-%d %H:%M")
        
        if dt_end <= dt_start:
            print("\n[Ошибка]: Время финиша должно быть позже старта!")
            input("\nНажмите Enter...")
            return
            
        duration_hours = max(round((dt_end - dt_start).total_seconds() / 3600.0, 1), 1.0)
    except ValueError:
        print("\n[Ошибка]: Неверный формат даты и времени!")
        input("\nНажмите Enter...")
        return

    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        
        # 1. Проверка техники
        cursor.execute("SELECT status, current_hours FROM Equipment WHERE id = ?", (equipment_id,))
        eq_data = cursor.fetchone()
        if not eq_data:
            print("\n[Ошибка]: Техника с таким ID не найдена!")
            input("\nНажмите Enter...")
            return
        if eq_data[0] == 'maintenance':
            print("\n[Ошибка]: Эта техника сейчас находится на ТО!")
            input("\nНажмите Enter...")
            return
            
        # 2. Получение тарифа с учетом всех условий
        cursor.execute("SELECT base_price, route_name, is_weekend FROM Tariffs WHERE id = ?", (tariff_id,))
        tariff_data = cursor.fetchone()
        if not tariff_data:
            print("\n[Ошибка]: Тариф не найден!")
            input("\nНажмите Enter...")
            return
            
        base_price = tariff_data[0]
        route_name = tariff_data[1]
        tariff_is_weekend = tariff_data[2]
        
        # 3. АВТОМАТИЧЕСКИЙ РАСЧЕТ НАЦЕНКИ ЗА ВЫХОДНОЙ
        # weekday() возвращает 5 для субботы и 6 для воскресенья
        is_actual_weekend = 1 if dt_start.weekday() in [5, 6] else 0
        
        rate_multiplier = 1.0
        weekend_notice = ""
        
        # Если прокат оформляется на выходной день, автоматически накидываем 25% к стоимости
        if is_actual_weekend:
            rate_multiplier = 1.25
            weekend_notice = " (+25% наценка за выходной день)"
        
        # Итоговый расчет: Базовая цена * Время проката * Коэффициент дня недели
        final_cost = round(base_price * duration_hours * rate_multiplier, 2)
        
        print(f"\n-> Расчет: Маршрут '{route_name}', Время проката: {duration_hours} ч.{weekend_notice}")
        print(f"-> Итоговая стоимость: {final_cost} руб.")
        
        # 4. Запись в журнал бронирований
        # В поле status теперь записываем итоговую стоимость, чтобы оператор сразу видел выручку
        status_text = f"Оплачено: {final_cost}р"
        sql_query = """
            INSERT INTO Bookings (client_name, client_phone, equipment_id, tariff_id, booking_start, booking_end, status, is_synced)
            VALUES (?, ?, ?, ?, ?, ?, ?, 0)
        """
        cursor.execute(sql_query, (client_name, client_phone, equipment_id, tariff_id, start_str, end_str, status_text))
        
        # 5. Автоматическое обновление моточасов у техники
        new_hours = eq_data[1] + duration_hours
        cursor.execute("UPDATE Equipment SET current_hours = ? WHERE id = ?", (new_hours, equipment_id))
        
        conn.commit()
        print(f"\n[Успех]: Бронирование создано! Моточасы техники обновлены (+{duration_hours} мч).")
        
    except sqlite3.Error as e:
        print(f"\n[Ошибка базы данных]: {e}")
    finally:
        if conn: conn.close()
            
    input("\nНажмите Enter, чтобы вернуться в меню...")


def show_bookings():
    clear_screen()
    print("=== СИСТЕМА УПРАВЛЕНИЯ ПРОКАТОМ: ЖУРНАЛ БРОНИРОВАНИЙ ===")
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        
        sql_query = """
            SELECT b.id, b.client_name, e.board_number, t.route_name, b.booking_start, b.booking_end, b.status, b.is_synced
            FROM Bookings b
            JOIN Equipment e ON b.equipment_id = e.id
            JOIN Tariffs t ON b.tariff_id = t.id
        """
        cursor.execute(sql_query)
        rows = cursor.fetchall()
        
        if not rows:
            print("\n[Информация]: Журнал бронирований пока пуст.")
        else:
            print(f"{'ID':<3} | {'Клиент':<15} | {'Борт':<8} | {'Маршрут':<12} | {'Старт':<16} | {'Синхр.'}")
            print("-" * 75)
            for row in rows:
                sync_status = "ОК" if row[7] == 1 else "NEW"
                print(f"{row[0]:<3} | {row[1]:<15} | {row[2]:<8} | {row[3]:<12} | {row[4]:<16} | {sync_status}")
            
    except sqlite3.Error as e:
        print(f"Ошибка при работе с базой данных: {e}")
    finally:
        if conn: conn.close()
            
    input("\nНажмите Enter, чтобы вернуться в меню...")

def check_offline_sync():
    clear_screen()
    print("=== МОДУЛЬ OFFLINE-FIRST: СТАТУС СИНХРОНИЗАЦИИ ===")
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM Bookings WHERE is_synced = 0")
        unsynced_count = cursor.fetchone()[0]
        
        print(f"\n[Статус]: Найдено {unsynced_count} новых локальных записей.")
        
        print("\nДоступные тактические действия:")
        print("1. Синхронизировать с сервером (Имитация сети)")
        print("2. Экспортировать резервную копию на флешку (offline.csv)")
        print("0. Вернуться назад")
        
        choice = input("\nВыберите действие: ").strip()
        
        if choice == '1':
            if unsynced_count == 0:
                print("Нет данных для отправки.")
            else:
                cursor.execute("UPDATE Bookings SET is_synced = 1 WHERE is_synced = 0")
                conn.commit()
                print("[Успех]: Пакеты успешно отправлены. База синхронизирована!")
        elif choice == '2':
            cursor.execute("SELECT * FROM Bookings WHERE is_synced = 0")
            unsynced_rows = cursor.fetchall()
            if not unsynced_rows:
                print("Нет новых данных для аварийного экспорта.")
            else:
                with open('offline_bookings.csv', 'w', encoding='utf-8') as f:
                    f.write("id;client_name;phone;equipment_id;tariff_id;start;end;status\n")
                    for r in unsynced_rows:
                        f.write(f"{r[0]};{r[1]};{r[2]};{r[3]};{r[4]};{r[5]};{r[6]};{r[7]}\n")
                print("[Успех]: Файл offline_bookings.csv создан в папке скрипта! Можно забирать на флешку.")
                
    except sqlite3.Error as e:
        print(f"Ошибка буфера базы данных: {e}")
    finally:
        if conn: conn.close()
            
    input("\nНажмите Enter, чтобы вернуться в меню...")

def check_maintenance():
    clear_screen()
    print("=== СИСТЕМА УПРАВЛЕНИЯ ПРОКАТОМ: КОНТРОЛЬ ТЕХНИЧЕСКОГО ОБСЛУЖИВАНИЯ ===")
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("SELECT board_number, name, current_hours, next_service_hours, status FROM Equipment")
        rows = cursor.fetchall()
        
        print(f"{'Борт. №':<10} | {'Модель':<18} | {'Наработка':<9} | {'План ТО':<8} | {'Статус диагностики'}")
        print("-" * 80)
        
        for row in rows:
            board_num, model_name, current_h, next_h, db_status = row
            hours_left = round(next_h - current_h, 1)
            
            if db_status == 'maintenance':
                diag_status = "[В РЕМОНТЕ / НА ТО]"
            elif hours_left <= 0:
                diag_status = f"[КРИТИЧЕСКИЙ ПЕРЕРАСХОД: {abs(hours_left)} мч! СРОЧНО В ТО]"
            elif hours_left <= 5.0:
                diag_status = f"[ВНИМАНИЕ: ОСТАЛОСЬ {hours_left} мч]"
            else:
                diag_status = f"[В норме: запас {hours_left} мч]"
                
            print(f"{board_num:<10} | {model_name:<18} | {current_h:<9} | {next_h:<8} | {diag_status}")
            
    except sqlite3.Error as e:
        print(f"Ошибка модуля ТО: {e}")
    finally:
        if conn: conn.close()
            
    input("\nНажмите Enter, чтобы вернуться в меню...")

def add_new_equipment():
    clear_screen()
    print("=== СИСТЕМА УПРАВЛЕНИЯ ПРОКАТОМ: РЕГИСТРАЦИЯ ТЕХНИКИ ===")
    
    board_number = input("Введите уникальный бортовой номер (например, Квадро-04): ").strip()
    name = input("Введите модель (например, Stels Leopard 600): ").strip()
    eq_type = input("Введите тип (Квадроцикл / Снегоход / Болотоход): ").strip()
    reg_number = input("Введите гос. номер или VIN (если нет — нажмите Enter): ").strip()
    
    # Исправленная строка: используем строго 'not' вместо '!'
    if not board_number or not name or not eq_type:
        print("\n[Ошибка]: Бортовой номер, модель и тип обязательны к заполнению!")
        input("\nНажмите Enter...")
        return
        
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        
        sql_query = """
            INSERT INTO Equipment (board_number, name, type, reg_number, status, current_hours, next_service_hours)
            VALUES (?, ?, ?, ?, 'active', 0.0, 50.0)
        """
        cursor.execute(sql_query, (board_number, name, eq_type, reg_number if reg_number else None))
        conn.commit()
        print(f"\n[Успех]: Техника {board_number} ({name}) успешно добавлена в автопарк!")
        
    except sqlite3.Error as e:
        if "UNIQUE" in str(e):
            print(f"\n[Ошибка]: Техника с бортовым номером '{board_number}' уже существует!")
        else:
            print(f"\n[Ошибка базы данных]: {e}")
    finally:
        if conn: conn.close()
            
    input("\nНажмите Enter, чтобы вернуться в меню...")

def archive_equipment():
    clear_screen()
    print("=== СИСТЕМА УПРАВЛЕНИЯ ПРОКАТОМ: СПИСАНИЕ ТЕХНИКИ ===")
    
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        
        # Показываем только активную технику, которую можно списать
        cursor.execute("SELECT id, board_number, name, type FROM Equipment WHERE status != 'archived'")
        rows = cursor.fetchall()
        
        if not rows:
            print("\n[Информация]: В автопарке нет доступной техники для списания.")
            input("\nНажмите Enter...")
            return
            
        print(f"{'ID':<3} | {'Борт. №':<10} | {'Модель':<18} | {'Тип':<8}")
        print("-" * 45)
        for row in rows:
            print(f"{row[0]:<3} | {row[1]:<10} | {row[2]:<18} | {row[3]:<8}")
            
        eq_id = int(input("\nВведите ID техники, которую нужно УДАЛИТЬ (списать): "))
        
        # Проверяем, существует ли такой борт
        cursor.execute("SELECT board_number FROM Equipment WHERE id = ? AND status != 'archived'", (eq_id,))
        target = cursor.fetchone()
        
        if not target:
            print("\n[Ошибка]: Техника с таким ID не найдена!")
            input("\nНажмите Enter...")
            return
            
        confirm = input(f"Вы уверены, что хотите списать {target[0]}? (да/нет): ").strip().lower()
        if confirm == 'да':
            # Переводим в архив
            cursor.execute("UPDATE Equipment SET status = 'archived' WHERE id = ?", (eq_id,))
            conn.commit()
            print(f"\n[Успех]: Техника успешно списана и убрана из активного списка!")
        else:
            print("\nОперация отменена.")
            
    except ValueError:
        print("\n[Ошибка]: ID должен быть числом!")
    except sqlite3.Error as e:
        print(f"\n[Ошибка базы данных]: {e}")
    finally:
        if conn: conn.close()
            
    input("\nНажмите Enter, чтобы вернуться в меню...")


def main_menu():
    while True:
        clear_screen()
        print("==================================================")
        print("       УНИВЕРСАЛЬНОЕ КОРОБОЧНОЕ ПО ДЛЯ ПРОКАТА    ")
        print("==================================================")
        print("1. Вывести список техники (Проверка автопарка)")
        print("2. Просмотреть действующие тарифы")
        print("3. Оформить новый прокат (Авторасчет цены и мч)")
        print("4. Проверить журнал бронирований (JOIN-запрос)")
        print("5. Модуль Offline-синхронизации (CSV-экспорт)")
        print("6. Контроль моточасов и ТО (Диагностика)")
        print("7. Внести новую технику в базу (Расширение)")
        print("8. Удалить (списать) технику из автопарка")  # Наш новый пункт
        print("0. Выход из системы")
        print("==================================================")
        
        choice = input("Выберите тактическое действие: ").strip()
        
        if choice == '1': check_system()
        elif choice == '2': show_tariffs()
        elif choice == '3': create_booking()
        elif choice == '4': show_bookings()
        elif choice == '5': check_offline_sync()
        elif choice == '6': check_maintenance()
        elif choice == '7': add_new_equipment()
        elif choice == '8': archive_equipment()  # Вызов функции мягкого удаления
        elif choice == '0': 
            print("\nЗавершение работы терминала. До связи!")
            return
if __name__ == "__main__":
    main_menu()

