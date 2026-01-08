from rest_framework import serializers
from .models import Author, Book, Reader, Loan, Library

class AuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Author
        fields = '__all__'

class LibrarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Library
        fields = '__all__'

class BookSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source='author.__str__', read_only=True)
    # Показуємо назви бібліотек у списку
    library_details = LibrarySerializer(source='libraries', many=True, read_only=True)

    class Meta:
        model = Book
        fields = ['id', 'title', 'isbn', 'author', 'author_name', 'genre', 
                  'published_date', 'available_copies', 'libraries', 'library_details']

class ReaderSerializer(serializers.ModelSerializer):
    username = serializers.ReadOnlyField(source='user.username')
    
    class Meta:
        model = Reader
        fields = ['id', 'username', 'phone', 'address']

class LoanSerializer(serializers.ModelSerializer):
    book_title = serializers.ReadOnlyField(source='book.title')
    
    class Meta:
        model = Loan
        fields = ['id', 'book', 'book_title', 'reader', 'loan_date', 'return_date', 'is_returned']
        read_only_fields = ['loan_date']