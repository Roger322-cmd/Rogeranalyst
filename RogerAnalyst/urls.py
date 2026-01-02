from django.urls import path
from .views import PostListView, PostDetailView, PostCreateView, PostUpdateView, PostDeleteView, UserPostListView
from . import views
from django.views.generic import TemplateView


from RogerAnalyst import views as core_views

urlpatterns = [
    path('', PostListView.as_view(), name='RogerAnalyst-home'),
    path("data-access/", core_views.data_access_request, name="data-access"),
    path("verify-access/<uuid:code>/", core_views.verify_access_request, name="verify-access"),
    path("delete-my-data/", core_views.delete_my_data, name="delete-my-data"), 
    path("verify-delete/<uuid:code>/", core_views.verify_delete_request, name="verify-delete"), 
    path("", core_views.home, name="RogerAnalyst-home"),
    path("legal/<slug:slug>/", core_views.legal_page_view, name="legal-page"),
    path(".well-known/security.txt", TemplateView.as_view(template_name="security.txt", content_type="text/plain"), name="security-txt"),
    path('user/<str:username>', UserPostListView.as_view(), name='user-posts'),
    path("csp-report/", core_views.csp_report, name="csp-report"),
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
