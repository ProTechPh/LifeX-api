from django.contrib import admin
from django.urls import path, include
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('schema/', SpectacularAPIView.as_view(), name='schema-root'),
    path('docs/', SpectacularSwaggerView.as_view(url_name='schema-root'), name='docs-root'),
    path('auth/', include('accounts.urls')),
    path('registration/', include('patients.registration_urls')),
    path('patients/', include('patients.urls')),
    path('face/', include('patients.face_urls')),
    path('queue/', include('clinic.queue_urls')),
    path('nurse/', include('clinic.nurse_urls')),
    path('doctor/', include('clinic.doctor_urls')),
    path('api-admin/', include('accounts.admin_urls')),
    path('blockchain/', include('integrations.urls')),
]
