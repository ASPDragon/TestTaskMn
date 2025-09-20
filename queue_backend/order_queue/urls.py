from django.urls import path

from order_queue.views import item_list

urlpatterns = [
    path("items/", item_list, name="item-list"),
]