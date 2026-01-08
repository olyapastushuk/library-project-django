from django.shortcuts import render, redirect, get_object_or_404
from django.core.mail import send_mail
from django.conf import settings
from django.contrib.auth.decorators import login_required, user_passes_test
from django.utils import timezone
from django.contrib import messages
from django.contrib.auth import login

from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Author, Book, Reader, Loan, Library
from .serializers import AuthorSerializer, BookSerializer, ReaderSerializer, LoanSerializer, LibrarySerializer
from .forms import BookForm, AuthorForm, RegisterForm, UserLoginForm

# ==========================================
# ЧАСТИНА 1: API (Для CLI та програм)
# ==========================================

class AuthorViewSet(viewsets.ModelViewSet):
    queryset = Author.objects.all()
    serializer_class = AuthorSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

class BookViewSet(viewsets.ModelViewSet):
    queryset = Book.objects.all()
    serializer_class = BookSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    # --- Дія для API: ВЗЯТИ КНИГУ ---
    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def borrow(self, request, pk=None):
        book = self.get_object()
        
        if book.available_copies > 0:
            book.available_copies -= 1
            book.save()
            
            reader, _ = Reader.objects.get_or_create(user=request.user, defaults={'phone': '', 'address': ''})
            Loan.objects.create(book=book, reader=reader)
            
            try:
                send_mail(
                    subject=f'📚 Ви взяли книгу: {book.title}',
                    message=f'Вітаємо! Ви взяли книгу "{book.title}".',
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[request.user.email], 
                    fail_silently=False,
                )
            except Exception as e:
                print(f"Помилка пошти: {e}")

            return Response({'status': 'book borrowed', 'copies_left': book.available_copies})
        else:
            return Response({'error': 'Книг більше немає!'}, status=status.HTTP_400_BAD_REQUEST)

    # --- Дія для API: ПОВЕРНУТИ КНИГУ ---
    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def return_book(self, request, pk=None):
        book = self.get_object()
        
        try:
            # Безпечне отримання профілю
            if not hasattr(request.user, 'reader'):
                return Response({'error': 'У вас немає профілю читача!'}, status=status.HTTP_400_BAD_REQUEST)

            reader = request.user.reader
            loan = Loan.objects.filter(book=book, reader=reader, is_returned=False).first()
            
            if not loan:
                return Response({'error': 'Ви не брали цю книгу або вже повернули!'}, status=status.HTTP_400_BAD_REQUEST)
            
            loan.is_returned = True
            loan.return_date = timezone.now().date()
            loan.save()
            
            book.available_copies += 1
            book.save()

            send_mail(
                subject=f'✅ Книгу повернуто: {book.title}',
                message=f'Дякуємо! Ви успішно повернули книгу "{book.title}".',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[request.user.email],
                fail_silently=True,
            )
            
            return Response({'status': 'book returned'})
            
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

class ReaderViewSet(viewsets.ModelViewSet):
    queryset = Reader.objects.all()
    serializer_class = ReaderSerializer

class LoanViewSet(viewsets.ModelViewSet):
    queryset = Loan.objects.all()
    serializer_class = LoanSerializer

class LibraryViewSet(viewsets.ModelViewSet):
    queryset = Library.objects.all()
    serializer_class = LibrarySerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]


# ==========================================
# ЧАСТИНА 2: ВЕБ-САЙТ (Для браузера)
# ==========================================

def register_view(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            email = form.cleaned_data.get('email')
            
            Reader.objects.create(user=user, phone='', address='Адреса не вказана')
            
            login(request, user)
            
            try:
                send_mail(
                    subject='🎉 Вітаємо в Бібліотеці!',
                    message=f'Привіт, {user.username}!\n\nВи успішно зареєструвалися.',
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[email],
                    fail_silently=False,
                )
                messages.success(request, f'Акаунт створено! Лист відправлено на {email}')
            except Exception as e:
                print(f"❌ Помилка Email: {e}")
                messages.warning(request, f'Акаунт створено, але лист не пішов. Перевірте налаштування пошти.')
            
            return redirect('home')
        else:
            messages.error(request, 'Помилка у формі. Перевірте дані.')
    else:
        form = RegisterForm()
    
    return render(request, 'core/users/register.html', {'form': form})

def is_staff_user(user):
    return user.is_staff

def book_list_view(request):
    library_id = request.GET.get('library')
    author_id = request.GET.get('author')
    
    books = Book.objects.all()
    
    if library_id:
        books = books.filter(libraries__id=library_id)
    if author_id:
        books = books.filter(author_id=author_id)
    
    libraries = Library.objects.all()
    authors = Author.objects.all()
    
    return render(request, 'core/book_list.html', {
        'books': books, 
        'authors': authors,
        'libraries': libraries,
        'selected_library': int(library_id) if library_id and library_id.isdigit() else None
    })

@login_required
def borrow_book_web(request, pk):
    """Кнопка 'Взяти' на сайті"""
    if request.method == 'POST':
        book = get_object_or_404(Book, pk=pk)
        if book.available_copies > 0:
            book.available_copies -= 1
            book.save()
            
            reader, _ = Reader.objects.get_or_create(user=request.user, defaults={'phone': '', 'address': ''})
            Loan.objects.create(book=book, reader=reader)

            messages.success(request, f'Ви успішно взяли книгу "{book.title}"!')

            try:
                send_mail(
                    subject=f'📚 Сайт: Ви взяли книгу {book.title}',
                    message=f'Це підтвердження, що ви взяли книгу "{book.title}".',
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[request.user.email],
                    fail_silently=False,
                )
            except Exception as e:
                messages.warning(request, f"Книгу взято, але помилка пошти: {e}")
        else:
            messages.error(request, 'Книг більше немає!')
            
    return redirect('home')

@login_required
def return_book_web(request, pk):
    """Кнопка 'Повернути' в кабінеті"""
    if request.method == 'POST':
        book = get_object_or_404(Book, pk=pk)
        try:
            if not hasattr(request.user, 'reader'):
                 messages.error(request, 'Помилка профілю читача.')
                 return redirect('profile')

            reader = request.user.reader
            loan = Loan.objects.filter(book=book, reader=reader, is_returned=False).first()
            
            if loan:
                loan.is_returned = True
                loan.return_date = timezone.now().date()
                loan.save()
                
                book.available_copies += 1
                book.save()
                
                messages.success(request, f'Дякуємо! Ви повернули книгу "{book.title}".')
                
                send_mail(
                    subject=f'✅ Сайт: Книгу повернуто {book.title}',
                    message=f'Ви повернули книгу "{book.title}".',
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[request.user.email], 
                    fail_silently=True,
                )
            else:
                messages.error(request, 'Помилка: активну позику не знайдено.')
        except Exception as e:
            messages.error(request, f'Помилка: {e}')
            
    return redirect('profile')

@user_passes_test(is_staff_user)
def add_book_view(request):
    if request.method == 'POST':
        form = BookForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('home')
    else:
        form = BookForm()
    return render(request, 'core/form.html', {'form': form, 'title': 'Додати книгу'})

@user_passes_test(is_staff_user)
def add_author_view(request):
    if request.method == 'POST':
        form = AuthorForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('home')
    else:
        form = AuthorForm()
    return render(request, 'core/form.html', {'form': form, 'title': 'Додати автора'})

@user_passes_test(is_staff_user)
def delete_book_view(request, pk):
    book = get_object_or_404(Book, pk=pk)
    if request.method == 'POST':
        book.delete()
        return redirect('home')
    return render(request, 'core/confirm_delete.html', {'object': book})

@login_required
def profile_view(request):
    if hasattr(request.user, 'reader'):
        reader = request.user.reader
        loans = Loan.objects.filter(reader=reader).order_by('-loan_date')
    else:
        loans = []
        messages.info(request, "У вас ще немає історії читання.")
    
    return render(request, 'core/users/profile.html', {'loans': loans})