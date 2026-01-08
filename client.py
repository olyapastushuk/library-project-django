import requests
import getpass
import datetime

BASE_URL = 'http://127.0.0.1:8000/api/'

def get_input_or_back(prompt):
    value = input(f"{prompt} (або '0' для назад): ")
    if value.strip() == '0':
        return None
    return value

def get_headers(token):
    return {'Authorization': f'Bearer {token}'}

# --- ДОПОМІЖНІ ФУНКЦІЇ ОТРИМАННЯ ДАНИХ ---

def get_list(endpoint, token):
    try:
        response = requests.get(f'{BASE_URL}{endpoint}/', headers=get_headers(token))
        if response.status_code == 200:
            return response.json()
    except:
        pass
    return []

# --- ВІДОБРАЖЕННЯ ТАБЛИЦЬ ---

def print_table(items, title, columns):
    print(f"\n--- {title} ---")
    header = " | ".join([f"{col:<15}" for col in columns])
    print(header)
    print("-" * len(header))
    for item in items:
        row = []
        for col in columns:
            val = item.get(col.lower().replace(" ", "_"), "N/A")
            row.append(f"{str(val):<15}")
        print(" | ".join(row))

# --- РОБОТА З БІБЛІОТЕКАМИ ---

def view_libraries(token):
    libs = get_list('libraries', token)
    if libs:
        print_table(libs, "СПИСОК БІБЛІОТЕК", ["ID", "Name", "Address"])
        input("\nНатисніть Enter...")
    else:
        print("Бібліотек не знайдено.")

def add_library(token):
    print("\n--- 🏢 ДОДАВАННЯ БІБЛІОТЕКИ ---")
    name = get_input_or_back("Назва")
    if not name: return
    address = get_input_or_back("Адреса")
    if not address: return

    res = requests.post(f'{BASE_URL}libraries/', json={"name": name, "address": address}, headers=get_headers(token))
    if res.status_code == 201:
        print("🎉 Бібліотеку створено!")
    else:
        print(f"❌ Помилка: {res.text}")

# --- РОБОТА З КНИГАМИ ---

def add_book(token):
    print("\n--- ✍️ ДОДАВАННЯ КНИГИ ---")
    
    # 1. Вибір автора
    authors = get_list('authors', token)
    print_table(authors, "ВИБЕРІТЬ ID АВТОРА", ["ID", "First_Name", "Last_Name"])
    author_id = get_input_or_back("Введіть ID автора")
    if not author_id: return

    # 2. Дані книги
    title = get_input_or_back("Назва книги")
    if not title: return
    isbn = get_input_or_back("ISBN")
    if not isbn: return
    genre = get_input_or_back("Жанр")
    if not genre: return
    
    # 3. Вибір бібліотек (Many-to-Many)
    libs = get_list('libraries', token)
    print_table(libs, "ДОСТУПНІ БІБЛІОТЕКИ", ["ID", "Name"])
    print("Введіть ID бібліотек через кому (напр: 1,2)")
    lib_ids_raw = get_input_or_back("ID бібліотек")
    if lib_ids_raw is None: return
    lib_ids = [int(x.strip()) for x in lib_ids_raw.split(",") if x.strip().isdigit()]

    # 4. Кількість та дата
    copies = input("Кількість копій (за замовчуванням 1): ") or "1"
    year = input("Рік видання (YYYY): ") or "2024"

    data = {
        "title": title,
        "isbn": isbn,
        "author": int(author_id),
        "libraries": lib_ids,
        "genre": genre,
        "available_copies": int(copies),
        "published_date": f"{year}-01-01"
    }

    res = requests.post(f'{BASE_URL}books/', json=data, headers=get_headers(token))
    if res.status_code == 201:
        print("🎉 Книгу успішно додано!")
    else:
        print(f"❌ Помилка: {res.text}")

def list_all_books(token):
    books = get_list('books', token)
    print(f"\n📚 Всього книг: {len(books)}")
    for b in books:
        author = b.get('author_name', f"ID: {b['author']}")
        # Отримуємо назви бібліотек з вкладеного серіалізатора
        libs = ", ".join([l['name'] for l in b.get('library_details', [])])
        print(f"- {b['title']} [{b['genre']}] | Автор: {author}")
        print(f"  🏢 Бібліотеки: {libs if libs else 'Не вказано'}")
    input("\nНатисніть Enter...")

# --- ІНШІ ОПЕРАЦІЇ ---

def borrow_book(token):
    book_id = get_input_or_back("\nВведіть ID книги")
    if not book_id: return
    res = requests.post(f'{BASE_URL}books/{book_id}/borrow/', headers=get_headers(token))
    if res.status_code == 200:
        print("🎉 Успішно! Лист відправлено.")
    else:
        print(f"❌ Помилка: {res.json().get('error', res.text)}")

def main():
    print("=== 📚 БІБЛІОТЕКА CLI v3.0 (З філіями) ===")
    username = input("Логін: ")
    password = getpass.getpass("Пароль: ")

    auth_res = requests.post(f'{BASE_URL}token/', data={'username': username, 'password': password})

    if auth_res.status_code == 200:
        token = auth_res.json()['access']
        print("✅ Вхід успішний!")

        while True:
            print("\n" + "="*35)
            print(" 1. 📚 Всі книги      2. 👥 Всі автори")
            print(" 3. 🏢 Всі бібліотеки 4. ✍️  Додати книгу")
            print(" 5. 👤 Додати автора  6. 🏙️  Додати бібліотеку")
            print("-" * 35)
            print(" 7. 🗑️ Видалити книгу 8. 📖 Взяти книгу")
            print(" 9. ↩️ Повернути книгу 0. 🚪 Вихід")
            print("="*35)
            
            choice = input("\nВибір: ")

            if choice == '1': list_all_books(token)
            elif choice == '2': print_table(get_list('authors', token), "АВТОРИ", ["ID", "First_Name", "Last_Name"])
            elif choice == '3': view_libraries(token)
            elif choice == '4': add_book(token)
            elif choice == '5': # Логіка додавання автора з вашого коду
                fn = get_input_or_back("Ім'я")
                ln = get_input_or_back("Прізвище")
                if fn and ln:
                    requests.post(f'{BASE_URL}authors/', json={"first_name": fn, "last_name": ln}, headers=get_headers(token))
            elif choice == '6': add_library(token)
            elif choice == '8': borrow_book(token)
            elif choice == '0': break
    else:
        print("❌ Помилка входу.")

if __name__ == '__main__':
    main()