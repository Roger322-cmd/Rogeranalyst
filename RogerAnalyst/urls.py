from django.urls import path
from .views import PostListView, PostDetailView, PostCreateView, PostUpdateView, PostDeleteView, UserPostListView
from . import views

urlpatterns = [
    path('', PostListView.as_view(), name='RogerAnalyst-home'),
    path('user/<str:username>', UserPostListView.as_view(), name='user-posts'),
    path('post/<int:pk>/', PostDetailView.as_view(), name='post-detail'),
    path('post/new/', PostCreateView.as_view(), name='post-create'),
    path('post/<int:pk>/update', PostUpdateView.as_view(), name='post-update'),
    path('post/<int:pk>/delete', PostDeleteView.as_view(), name='post-delete'),
    path("post/<int:post_id>/comment/", views.add_comment, name="add_comment"),
    #path("post/<int:post_id>/like/", views.toggle_like, name="toggle_like"),
    path('about/', views.about, name='RogerAnalyst-about'),
    path('services/', views.services_list, name='services-list'),
    path('services/category/<slug:slug>/', views.category_detail, name='service-category'),
    path('services/<slug:slug>/', views.service_detail, name='service-detail'),
    path('services/request/success/<int:pk>/', views.service_request_success, name='service-request-success'),
    path("portfolio/", views.portfolio, name="portfolio"),
    path("portfolio/<slug:slug>/", views.portfolio_detail, name="portfolio-detail"),
    path("services/<int:pk>/status/", views.service_request_status, name="service-request-status"),


]