"""
URL configuration for Stock_Filter_Project project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from StockFilterApp import views
from StockFilterApp.Stock_Views import basic_refresh_views, user_views,csrf_views,top_stock_views,filter_worker_dispatcher_views,filted_result_views,record_info_views,log_views

urlpatterns = [
    path('admin/', admin.site.urls),
    # path('reich/user_register_ajax/', user_views.user_register_ajax),
    path('stock/get_csrf_token_ajax/', csrf_views.get_csrf_token),
    path('stock/logout_ajax/', user_views.logout_ajax),
    path('stock/user_login_ajax/', user_views.user_login_ajax),
    path('stock/user_pass_modify_ajax/', user_views.user_pass_modify_ajax),
    path('stock/get_user_info_ajax/<int:user_id>/', user_views.get_user_info_ajax),
    path('stock/get_cur_user_info_ajax/', user_views.get_cur_user_info_ajax),
        
    path('stock/get_top_stock_list_ajax/', top_stock_views.get_top_stock_list_ajax),



    path('stock/clear_worker_ajax/', filter_worker_dispatcher_views.clear_worker_ajax),
    path('stock/stop_worker_ajax/', filter_worker_dispatcher_views.stop_worker_ajax),
    path('stock/restart_worker_ajax/', filter_worker_dispatcher_views.restart_worker_ajax),
    path('stock/start_new_worker_ajax/', filter_worker_dispatcher_views.start_new_worker_ajax),
    
    path('stock/get_result_detail_ajax/', filted_result_views.get_result_detail_ajax),

    path('stock/get_record_info_ajax/', record_info_views.get_record_info_ajax),
    path('stock/get_result_record_ajax/', filted_result_views.get_result_record_ajax),

    path('stock/get_filter_basic_info_ajax/', basic_refresh_views.get_filter_basic_info_ajax),

    path('stock/get_basic_refresher_info_ajax/', basic_refresh_views.get_basic_refresher_info_ajax),
    path('stock/get_basic_refresher_job_size_ajax/', basic_refresh_views.get_basic_refresher_job_size_ajax),
    path('stock/start_basic_refresher_ajax/', basic_refresh_views.start_basic_refresher_ajax),
    path('stock/stop_basic_refresher_ajax/', basic_refresh_views.stop_basic_refresher_ajax),
    path('stock/clear_basic_refresher_job_queue_ajax/', basic_refresh_views.clear_basic_refresher_job_queue_ajax),

    path('stock/get_daily_refresh_report_ajax/', basic_refresh_views.get_daily_refresh_report_ajax),
    path('stock/get_stock_list_by_lasted_date_ajax/', basic_refresh_views.get_stock_list_by_lasted_date_ajax),
    path('stock/list_logs_ajax/', log_views.list_logs_ajax),
    path('stock/del_log_ajax/', log_views.del_log_ajax),



    #path('stock/refresh_stock_meta_ajax/', views.get_csrf_token),

]
