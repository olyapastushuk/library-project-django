from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.core import mail
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from .models import Book, Author, Reader, Loan
from datetime import date

# ==========================================
# 1. ТЕСТИ МОДЕЛЕЙ (Перевірка бази даних)
# ==========================================
class ModelTests(TestCase):
    def setUp(self):
        # ВИПРАВЛЕНО: Прибрали email, бо у моделі Author його немає
        self.author = Author.objects.create(first_name="Taras", last_name="Shevchenko")
        self.book = Book.objects.create(
            title="Kobzar",
            isbn="1234567890123",
            author=self.author,
            available_copies=5,
            published_date=date(1840, 1, 1)
        )

    def test_book_creation(self):
        """Перевіряємо, чи правильно створюється книга"""
        self.assertEqual(self.book.title, "Kobzar")
        self.assertEqual(self.book.available_copies, 5)
        self.assertEqual(str(self.book), "Kobzar")

    def test_negative_copies_validation(self):
        """Перевіряємо, що не можна встановити -1 копію"""
        self.book.available_copies = -1
        from django.core.exceptions import ValidationError
        with self.assertRaises(ValidationError):
            self.book.full_clean()

# ==========================================
# 2. ТЕСТИ API (Логіка, Токени, Пошта)
# ==========================================
class APITests(APITestCase):
    def setUp(self):
        # Користувач з email для тестів пошти
        self.user = User.objects.create_user(
            username='api_user', 
            email='paollie29@gmail.com', 
            password='password123'
        )
        self.author = Author.objects.create(first_name="Ivan", last_name="Franko")
        self.book = Book.objects.create(
            title="Zakhar Berkut", 
            isbn="9876543210123", 
            author=self.author, 
            available_copies=2,
            published_date=date(1883, 1, 1)
        )
        
        # Отримуємо токен
        response = self.client.post('/api/token/', {'username': 'api_user', 'password': 'password123'})
        self.token = response.data['access']

    def test_borrow_book_success(self):
        """Тест: Авторизований юзер успішно бере книгу"""
        self.client.credentials(HTTP_AUTHORIZATION='Bearer ' + self.token)
        url = f'/api/books/{self.book.id}/borrow/'
        
        response = self.client.post(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Перевіряємо базу
        self.book.refresh_from_db()
        self.assertEqual(self.book.available_copies, 1) 
        
        # Перевіряємо пошту
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Ви взяли книгу', mail.outbox[0].subject)

    def test_borrow_book_unauthorized(self):
        """Тест: Анонім НЕ може взяти книгу (Без токена)"""
        url = f'/api/books/{self.book.id}/borrow/'
        response = self.client.post(url)
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        
        self.book.refresh_from_db()
        self.assertEqual(self.book.available_copies, 2)

    def test_return_book(self):
        """Тест: Повернення книги"""
        self.client.credentials(HTTP_AUTHORIZATION='Bearer ' + self.token)
        
        reader = Reader.objects.create(user=self.user)
        Loan.objects.create(book=self.book, reader=reader)
        self.book.available_copies = 1
        self.book.save()

        url = f'/api/books/{self.book.id}/return_book/'
        response = self.client.post(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.book.refresh_from_db()
        self.assertEqual(self.book.available_copies, 2)

# ==========================================
# 3. ТЕСТИ ВЕБ-САЙТУ (Сторінки, Доступи)
# ==========================================
class WebTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='web_user', password='password123')
        self.staff_user = User.objects.create_user(username='staff_user', password='password123', is_staff=True)
        
        self.author = Author.objects.create(first_name="Lesya", last_name="Ukrainka")
        self.book = Book.objects.create(
            title="Forest Song", 
            isbn="1111111111111", 
            author=self.author, 
            available_copies=3,
            published_date=date(1911, 1, 1)
        )

    def test_home_page_loads(self):
        """Тест: Головна сторінка відкривається (код 200) і показує книгу"""
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Forest Song")

    def test_add_book_page_restrictions(self):
        """Тест: Звичайного юзера не пускає на сторінку додавання книги"""
        self.client.login(username='web_user', password='password123')
        response = self.client.get(reverse('add_book'))
        
        # Має бути редірект (302)
        self.assertEqual(response.status_code, 302) 

    def test_staff_can_access_add_book(self):
        """Тест: Персонал (Staff) МОЖЕ бачити сторінку додавання книги"""
        self.client.login(username='staff_user', password='password123')
        response = self.client.get(reverse('add_book'))
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Додати книгу")