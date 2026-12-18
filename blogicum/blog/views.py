from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import AnonymousUser
from django.core.paginator import Paginator
from django.forms import Form
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import CommentForm, PostForm, ProfileForm
from .models import Category, Comment, Post, User
from .queries import visible_posts


def listing(request, template, posts, **context):
    paginator = Paginator(posts, 10)
    context['page_obj'] = paginator.get_page(request.GET.get('page'))
    return render(request, template, context)


def index(request):
    return listing(request, 'blog/index.html', visible_posts(AnonymousUser()))


def category_posts(request, category_slug):
    category = get_object_or_404(
        Category, slug=category_slug, is_published=True
    )
    posts = visible_posts(AnonymousUser()).filter(category=category)
    return listing(request, 'blog/category.html', posts, category=category)


def profile(request, username):
    author = get_object_or_404(User, username=username)
    posts = visible_posts(request.user).filter(author=author)
    return listing(request, 'blog/profile.html', posts, profile=author)


@login_required
def edit_profile(request):
    form = ProfileForm(request.POST if request.method == 'POST' else None,
                       instance=request.user)
    if form.is_valid():
        author = form.save()
        return redirect('blog:profile', author.username)
    return render(request, 'blog/user.html', {'form': form})


def show_post(request, post, form):
    return render(request, 'blog/detail.html', {
        'post': post, 'form': form,
        'comments': post.comments.select_related('author'),
    })


def post_detail(request, post_id):
    post = get_object_or_404(visible_posts(request.user), pk=post_id)
    return show_post(request, post, CommentForm())


@login_required
def write_post(request, post_id=None):
    post = (get_object_or_404(Post, pk=post_id) if post_id
            else Post(author=request.user))
    if post.author_id != request.user.pk:
        return redirect('blog:post_detail', post.pk)
    form = PostForm(request.POST if request.method == 'POST' else None,
                    request.FILES or None, instance=post)
    if form.is_valid():
        form.save()
        if post_id:
            return redirect('blog:post_detail', post.pk)
        return redirect('blog:profile', request.user.username)
    return render(request, 'blog/create.html', {'form': form})


@login_required
def delete_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if post.author_id != request.user.pk:
        return redirect('blog:post_detail', post.pk)
    if request.method == 'POST':
        post.delete()
        return redirect('blog:profile', request.user.username)
    form = Form()
    form.instance = post
    return render(request, 'blog/create.html', {'form': form})


@login_required
@require_POST
def add_comment(request, post_id):
    post = get_object_or_404(visible_posts(request.user), pk=post_id)
    form = CommentForm(request.POST, instance=Comment(author=request.user,
                                                      post=post))
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post.pk)
    return show_post(request, post, form)


@login_required
def change_comment(request, post_id, comment_id, delete=False):
    comment = get_object_or_404(Comment, pk=comment_id, post_id=post_id,
                                author=request.user)
    form = CommentForm(request.POST if request.method == 'POST' else None,
                       instance=comment)
    if request.method == 'POST' and delete:
        comment.delete()
        return redirect('blog:post_detail', post_id)
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id)
    return render(request, 'blog/comment.html', {
        'comment': comment, 'form': Form() if delete else form,
    })
