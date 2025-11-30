from django.shortcuts import render
from django.http import HttpResponse


# Create your views here.
#  a view function is a function that takes a request and gives response
# request-> response
# request handler.

def say_hello(request):
    # take data from db
    # transform data
    # send emails
    return HttpResponse("Hello World")