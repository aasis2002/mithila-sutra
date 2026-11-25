from django.urls import path
from . import views
from . import analytics_views

urlpatterns = [
    # ---------------------------------------------------------
    # Public Storefront
    # ---------------------------------------------------------
    path('', views.HomeView.as_view(), name='home'),
    path('new-arrivals/', views.NewArrivalsView.as_view(), name='new_arrivals'),
    path('gallery/', views.GalleryView.as_view(), name='gallery'),
    path('products/', views.ProductListView.as_view(), name='product_list'),
    path('products/<slug:slug>/', views.ProductDetailView.as_view(), name='product_detail'),
    path('categories/', views.CategoryListView.as_view(), name='category_list'),
    path('categories/<slug:slug>/', views.CategoryDetailView.as_view(), name='category_detail'),
    path('about/', views.AboutView.as_view(), name='about'),
    path('stamp-card/', views.StampCardView.as_view(), name='stamp_card'),
    path('contact/', views.ContactView.as_view(), name='contact'),
    path('health/', views.health_check, name='health_check'),
    path('api/search-suggestions/', views.search_suggestions_api, name='search_suggestions_api'),
    path('api/track-whatsapp/', analytics_views.track_whatsapp_click, name='track_whatsapp_click'),

    # ---------------------------------------------------------
    # Staff & Business Intelligence Dashboard
    # ---------------------------------------------------------
    path('dashboard/login/', views.DashboardLoginView.as_view(), name='dashboard_login'),
    path('dashboard/logout/', views.dashboard_logout_view, name='dashboard_logout'),
    path('dashboard/', analytics_views.dashboard_overview_bi, name='dashboard_home'),
    path('dashboard/analytics/traffic/', analytics_views.dashboard_analytics_traffic, name='dashboard_analytics_traffic'),
    path('dashboard/analytics/products/', analytics_views.dashboard_analytics_products, name='dashboard_analytics_products'),
    path('dashboard/whatsapp-enquiries/', analytics_views.dashboard_whatsapp_enquiries, name='dashboard_whatsapp_enquiries'),
    path('dashboard/rewards/', analytics_views.dashboard_rewards, name='dashboard_rewards'),
    path('dashboard/analytics/loyalty/', analytics_views.dashboard_analytics_loyalty, name='dashboard_analytics_loyalty'),
    path('dashboard/reports/', analytics_views.dashboard_reports, name='dashboard_reports'),
    
    # Dashboard Categories
    path('dashboard/categories/', views.dashboard_category_list, name='dashboard_category_list'),
    path('dashboard/categories/create/', views.dashboard_category_create, name='dashboard_category_create'),
    path('dashboard/categories/<int:pk>/edit/', views.dashboard_category_edit, name='dashboard_category_edit'),
    path('dashboard/categories/<int:pk>/delete/', views.dashboard_category_delete, name='dashboard_category_delete'),
    
    # Dashboard Products
    path('dashboard/products/', views.dashboard_product_list, name='dashboard_product_list'),
    path('dashboard/products/create/', views.dashboard_product_create, name='dashboard_product_create'),
    path('dashboard/products/<int:pk>/edit/', views.dashboard_product_edit, name='dashboard_product_edit'),
    path('dashboard/products/<int:pk>/delete/', views.dashboard_product_delete, name='dashboard_product_delete'),
    path('dashboard/products/images/<int:pk>/delete/', views.dashboard_product_image_delete, name='dashboard_product_image_delete'),
    path('dashboard/products/images/<int:pk>/set-primary/', views.dashboard_product_image_set_primary, name='dashboard_product_image_set_primary'),
    
    # Dashboard Settings & Inquiries
    path('dashboard/settings/', views.dashboard_settings, name='dashboard_settings'),
    path('dashboard/inquiries/', views.dashboard_inquiries_list, name='dashboard_inquiries_list'),
    path('dashboard/inquiries/<int:pk>/toggle-read/', views.dashboard_inquiry_toggle_read, name='dashboard_inquiry_toggle_read'),
    path('dashboard/inquiries/<int:pk>/delete/', views.dashboard_inquiry_delete, name='dashboard_inquiry_delete'),

    # Dashboard Stamp Cards & Milestones
    path('dashboard/stamp-cards/', views.dashboard_stamp_cards, name='dashboard_stamp_cards'),
    path('dashboard/stamp-cards/create/', views.dashboard_stamp_card_create, name='dashboard_stamp_card_create'),
    path('dashboard/stamp-cards/<int:pk>/', analytics_views.dashboard_stamp_card_detail, name='dashboard_stamp_card_detail'),
    path('dashboard/stamp-cards/<int:pk>/edit/', views.dashboard_stamp_card_edit, name='dashboard_stamp_card_edit'),
    path('dashboard/stamp-cards/<int:pk>/adjust/', views.dashboard_stamp_card_adjust, name='dashboard_stamp_card_adjust'),
    path('dashboard/stamp-cards/<int:pk>/delete/', views.dashboard_stamp_card_delete, name='dashboard_stamp_card_delete'),
    path('dashboard/stamp-rewards/', views.dashboard_stamp_rewards, name='dashboard_stamp_rewards'),
    path('dashboard/stamp-rewards/create/', views.dashboard_stamp_reward_create, name='dashboard_stamp_reward_create'),
    path('dashboard/stamp-rewards/<int:pk>/edit/', views.dashboard_stamp_reward_edit, name='dashboard_stamp_reward_edit'),
    path('dashboard/stamp-rewards/<int:pk>/delete/', views.dashboard_stamp_reward_delete, name='dashboard_stamp_reward_delete'),
]

