from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.models import User
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.http import HttpResponse
from .models import Post, Comment, Category, Service, ServiceRequest, PortfolioCategory, PortfolioItem
from django.contrib.auth.decorators import login_required
from .forms import ServiceRequestForm
from django.urls import reverse
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required





def home(request):
    context = {
        'posts': Post.objects.all()
    }
    return render(request, 'RogerAnalyst/home.html', context)

class PostListView(ListView):
    model = Post
    template_name = 'RogerAnalyst/home.html' # <app>/<model>_<viewtype>.html
    context_object_name = 'posts'
    ordering = ['-date_posted']
    paginate_by = 5
    
class UserPostListView(ListView):
    model = Post
    template_name = 'RogerAnalyst/user_posts.html' # <app>/<model>_<viewtype>.html
    context_object_name = 'posts'
    paginate_by = 5
    
    def get_queryset(self):
        user = get_object_or_404(User, username=self.kwargs.get('username'))
        return Post.objects.filter(author=user).order_by('-date_posted')

class PostDetailView(DetailView):
    model = Post

class PostCreateView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    model = Post
    fields = ['title', 'content', 'image', 'video', 'document']
    
    def test_func(self):
        return self.request.user.is_superuser
    
    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)


class PostUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Post
    fields = ['title', 'content', 'image', 'video', 'document']
    
    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)
        
    def test_func(self):
        post = self.get_object()
        if self.request.user == post.author:
            return True
        return False

class PostDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Post
    success_url = '/'
    
    def test_func(self):
        post = self.get_object()
        if self.request.user == post.author:
            return True
        return False



def about(request):
    return render(request, 'RogerAnalyst/about.html', {'title': 'About'})

@login_required
def add_comment(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    if request.method == "POST":
        text = request.POST.get("text")
        Comment.objects.create(post=post, author=request.user, text=text)
    return redirect("post-detail", pk=post.id)

#@login_required
#def toggle_like(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    like, created = Like.objects.get_or_create(post=post, user=request.user)
    if not created:  # if already liked, remove it
        like.delete()
    return redirect("post-detail", pk=post.id)





def services_list(request):
    categories = Category.objects.prefetch_related('services').all()
    return render(request, 'RogerAnalyst/services.html', {'categories': categories})

def category_detail(request, slug):
    category = get_object_or_404(Category, slug=slug)
    return render(request, 'RogerAnalyst/category_detail.html', {'category': category})

def service_detail(request, slug):
    service = get_object_or_404(Service, slug=slug, active=True)
    if request.method == 'POST':
        form = ServiceRequestForm(request.POST, request.FILES)
        if form.is_valid():
            sr = form.save(commit=False)
            sr.service = service
            if request.user.is_authenticated:
                sr.user = request.user
            sr.save()
            messages.success(request, 'Request submitted. We will contact you about payment and delivery.')
            return redirect(reverse('service-request-success', args=[sr.id]))
    else:
        form = ServiceRequestForm()
    return render(request, 'RogerAnalyst/service_detail.html', {'service': service, 'form': form})

def service_request_success(request, pk):
    sr = get_object_or_404(ServiceRequest, pk=pk)
    return render(request, 'RogerAnalyst/service_request_success.html', {'request_obj': sr})

def request_status(request, pk):
    sr = get_object_or_404(ServiceRequest, pk=pk)
    return render(request, "RogerAnalyst/request_status.html", {"sr": sr})
def portfolio(request):
    categories = PortfolioCategory.objects.all()
    selected_category = request.GET.get("category")
    if selected_category:
        items = PortfolioItem.objects.filter(category__name=selected_category).order_by("-created_at")
    else:
        items = PortfolioItem.objects.all().order_by("-created_at")

    return render(request, "RogerAnalyst/portfolio.html", {
        "categories": categories,
        "items": items,
        "selected_category": selected_category
    })


def portfolio_detail(request, slug):
    item = get_object_or_404(PortfolioItem, slug=slug)
    return render(request, "RogerAnalyst/portfolio_detail.html", {"item": item})

@login_required
def service_request_status(request, pk):
    service_request = get_object_or_404(ServiceRequest, pk=pk)
    return render(request, "services/request_status.html", {"service_request": service_request})