from django.contrib import admin
from django.urls import path
from rest_framework.authtoken.views import obtain_auth_token

from accounts.views import RegisterView
from assessments.views import KnowledgeGapView, QuestionListView, SubmitAttemptView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/register/", RegisterView.as_view()),
    path("api/login/", obtain_auth_token),  # "username" field-e email pathate hobe
    path("api/questions/<str:kind>/", QuestionListView.as_view()),
    path("api/attempts/", SubmitAttemptView.as_view()),
    path("api/knowledge-gap/", KnowledgeGapView.as_view()),
]
