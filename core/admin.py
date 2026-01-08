from django.contrib import admin
from .models import Author, Book, Reader, Loan, Library

# 1. Реєстрація нової моделі Бібліотека
@admin.register(Library)
class LibraryAdmin(admin.ModelAdmin):
    list_display = ('name', 'address')
    search_fields = ('name', 'address')

# Налаштування відображення Авторів
@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name')
    search_fields = ('first_name', 'last_name')

# Налаштування відображення Книг
@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    # Додано відображення кількості філій, де є книга
    list_display = ('title', 'author', 'genre', 'available_copies', 'display_libraries')
    list_filter = ('genre', 'author', 'libraries') # Додано фільтр за бібліотекою
    search_fields = ('title', 'isbn')

    # Спеціальний метод для відображення списку бібліотек у таблиці
    def display_libraries(self, obj):
        return ", ".join([l.name for l in obj.libraries.all()])
    display_libraries.short_description = 'Бібліотеки'

# Налаштування відображення Читачів
@admin.register(Reader)
class ReaderAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone')

# Налаштування відображення Позик (Видачі)
@admin.register(Loan)
class LoanAdmin(admin.ModelAdmin):
    # Додано колонку 'library', щоб бачити, звідки взяли книгу
    list_display = ('book', 'reader', 'library', 'loan_date', 'return_date', 'is_returned')
    
    # Додано фільтр за бібліотекою
    list_filter = ('is_returned', 'library', 'loan_date')
    
    search_fields = ('book__title', 'reader__user__username')