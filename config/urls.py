from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views
from rest_framework.routers import DefaultRouter

from core import views as core_views 
from core.views import (
    AuthorViewSet, BookViewSet, ReaderViewSet, 
    LoanViewSet, LibraryViewSet,  
    book_list_view, 
    add_book_view, add_author_view, delete_book_view, 
    borrow_book_web, return_book_web
)

from core.forms import UserLoginForm 

from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

router = DefaultRouter()
router.register(r'authors', AuthorViewSet)
router.register(r'books', BookViewSet)
router.register(r'readers', ReaderViewSet)
router.register(r'loans', LoanViewSet)
router.register(r'libraries', LibraryViewSet) 

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # API адреси
    path('api/', include(router.urls)),
    path('api-auth/', include('rest_framework.urls')),
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # --- ГОЛОВНА СТОРІНКА ---
    path('', book_list_view, name='home'),

    path('add-book/', add_book_view, name='add_book'),
    path('add-author/', add_author_view, name='add_author'),
    path('delete-book/<int:pk>/', delete_book_view, name='delete_book'),
    path('borrow-book/<int:pk>/', borrow_book_web, name='borrow_book'),
    path('return-book/<int:pk>/', return_book_web, name='return_book'),
    
    path('profile/', core_views.profile_view, name='profile'),
    
    path('register/', core_views.register_view, name='register'),

    # --- ЛОГІН ---
    path('login/', auth_views.LoginView.as_view(
        template_name='core/users/login.html',
        authentication_form=UserLoginForm 
    ), name='login'),
    
    path('logout/', auth_views.LogoutView.as_view(next_page='home'), name='logout'),
]