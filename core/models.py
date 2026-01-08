from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from datetime import date

# 1. Нова модель: Бібліотека
class Library(models.Model):
    name = models.CharField(max_length=200, verbose_name="Назва бібліотеки")
    address = models.CharField(max_length=300, verbose_name="Адреса")

    class Meta:
        verbose_name = "Бібліотека"
        verbose_name_plural = "Бібліотеки"

    def __str__(self):
        return f"{self.name} ({self.address})"

class Author(models.Model):
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    bio = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

class Book(models.Model):
    title = models.CharField(max_length=200)
    isbn = models.CharField(max_length=13, unique=True)
    author = models.ForeignKey(Author, on_delete=models.CASCADE, related_name='books')
    published_date = models.DateField()
    genre = models.CharField(max_length=50, default='Fiction')
    
    # НОВЕ ПОЛЕ: Зв'язок з бібліотеками
    libraries = models.ManyToManyField(
        Library, 
        related_name='books', 
        verbose_name="Доступно в філіях"
    )
    
    available_copies = models.IntegerField(
        default=1,
        validators=[MinValueValidator(0, message="Кількість не може бути від'ємною!")]
    )

    def __str__(self):
        return self.title

class Reader(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    phone = models.CharField(max_length=20)
    address = models.TextField()

    def __str__(self):
        return self.user.username

class Loan(models.Model):
    book = models.ForeignKey(Book, on_delete=models.CASCADE)
    reader = models.ForeignKey(Reader, on_delete=models.CASCADE)
    # НОВЕ ПОЛЕ: В якій саме бібліотеці взяли книгу
    library = models.ForeignKey(
        Library, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True
    )
    loan_date = models.DateField(auto_now_add=True)
    return_date = models.DateField(null=True, blank=True)
    is_returned = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.reader} borrowed {self.book} from {self.library}"