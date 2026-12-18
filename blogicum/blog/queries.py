from django.db.models import Count, Q
from django.utils import timezone

from .models import Post


def visible_posts(user):
    visible = Q(is_published=True, category__is_published=True,
                pub_date__lte=timezone.now())
    if user.is_authenticated:
        visible |= Q(author=user)
    return Post.objects.filter(visible).select_related(
        'author', 'category', 'location'
    ).annotate(comment_count=Count('comments')).order_by('-pub_date', '-pk')
