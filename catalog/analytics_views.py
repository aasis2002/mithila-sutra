import csv
import json
from datetime import timedelta, datetime

from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.db import transaction
from django.db.models import Count, Q
from django.db.models.functions import TruncDate, TruncMonth
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from .models import (
    Category, Product, SiteSettings, ContactInquiry,
    StampReward, CustomerStampCard, StampRedemption, StampAuditLog,
    PageViewEvent, WhatsAppEnquiry
)


def staff_required(view_func):
    return user_passes_test(
        lambda u: u.is_authenticated and (u.is_staff or u.is_superuser),
        login_url='dashboard_login'
    )(view_func)


def parse_date_range(request):
    """Parse daily/weekly/monthly/custom date filters safely."""
    now = timezone.now()
    period = request.GET.get('period', 'monthly')
    start_str = request.GET.get('start_date', '').strip()
    end_str = request.GET.get('end_date', '').strip()

    end_dt = now
    if period == 'daily':
        start_dt = now.replace(hour=0, minute=0, second=0, microsecond=0)
    elif period == 'weekly':
        start_dt = now - timedelta(days=7)
    elif period == 'custom' and start_str:
        try:
            start_dt = timezone.make_aware(datetime.strptime(start_str, '%Y-%m-%d'))
        except ValueError:
            start_dt = now - timedelta(days=30)
        if end_str:
            try:
                end_dt = timezone.make_aware(datetime.strptime(end_str, '%Y-%m-%d')).replace(hour=23, minute=59, second=59)
            except ValueError:
                pass
    else:
        period = 'monthly'
        start_dt = now - timedelta(days=30)

    return {
        'period': period,
        'start_dt': start_dt,
        'end_dt': end_dt,
        'start_date': start_dt.strftime('%Y-%m-%d'),
        'end_date': end_dt.strftime('%Y-%m-%d'),
    }


@csrf_exempt
def track_whatsapp_click(request):
    """
    Lightweight beacon endpoint to record WhatsApp enquiry clicks.
    Uses unique event_uid to prevent duplicate tracking.
    """
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)

    try:
        data = json.loads(request.body.decode('utf-8') or '{}')
    except Exception:
        data = {}

    event_uid = (data.get('event_uid') or '').strip()[:64]
    if event_uid and WhatsAppEnquiry.objects.filter(event_uid=event_uid).exists():
        return JsonResponse({'status': 'duplicate_ignored'})

    product = None
    product_id = data.get('product_id')
    if product_id:
        product = Product.objects.filter(pk=product_id).first()

    source = (data.get('source') or 'hero')[:30]
    valid_sources = {c[0] for c in WhatsAppEnquiry.SOURCE_CHOICES}
    if source not in valid_sources:
        source = 'hero'

    visitor_id = request.COOKIES.get('ms_vid', '')[:64]

    enquiry = WhatsAppEnquiry.objects.create(
        event_uid=event_uid or None,
        visitor_id=visitor_id,
        product=product,
        source=source,
        status='new',
    )
    return JsonResponse({'status': 'recorded', 'reference': enquiry.reference})


@staff_required
def dashboard_overview_bi(request):
    """
    Section 1: Executive Overview — 10 real KPIs, date filters, and Chart.js trends.
    """
    dr = parse_date_range(request)
    pv_qs = PageViewEvent.objects.filter(created_at__range=(dr['start_dt'], dr['end_dt']))
    wa_qs = WhatsAppEnquiry.objects.filter(created_at__range=(dr['start_dt'], dr['end_dt']))

    total_page_views = pv_qs.count()
    unique_visitors = pv_qs.values('visitor_id').distinct().count()
    returning_visitors = pv_qs.filter(is_returning=True).values('visitor_id').distinct().count()
    retention_rate = round((returning_visitors / unique_visitors) * 100, 1) if unique_visitors else 0.0

    total_product_views = pv_qs.filter(product__isnull=False).count()
    most_viewed_products = (
        pv_qs.filter(product__isnull=False)
        .values('product__id', 'product__name', 'product__slug', 'product__category__name')
        .annotate(views=Count('id'))
        .order_by('-views')[:5]
    )

    wa_clicks = wa_qs.count()
    contact_count = ContactInquiry.objects.filter(created_at__range=(dr['start_dt'], dr['end_dt'])).count()
    total_enquiries = wa_clicks + contact_count
    confirmed_enquiries = wa_qs.filter(status__in=['confirmed', 'completed']).count()

    new_arrival_views = pv_qs.filter(product__is_new_arrival=True).count()
    new_arrival_wa = wa_qs.filter(product__is_new_arrival=True).count()
    new_arrivals_engagement = new_arrival_views + new_arrival_wa

    # Daily trend chart data
    daily_pv = list(
        pv_qs.annotate(day=TruncDate('created_at'))
        .values('day')
        .annotate(views=Count('id'), visitors=Count('visitor_id', distinct=True))
        .order_by('day')
    )
    daily_wa = {
        row['day']: row['clicks']
        for row in wa_qs.annotate(day=TruncDate('created_at')).values('day').annotate(clicks=Count('id'))
    }

    chart_labels = [row['day'].strftime('%b %d') for row in daily_pv]
    chart_views = [row['views'] for row in daily_pv]
    chart_visitors = [row['visitors'] for row in daily_pv]
    chart_wa = [daily_wa.get(row['day'], 0) for row in daily_pv]

    context = {
        'active_tab': 'overview',
        'dr': dr,
        'total_page_views': total_page_views,
        'unique_visitors': unique_visitors,
        'returning_visitors': returning_visitors,
        'retention_rate': retention_rate,
        'total_product_views': total_product_views,
        'most_viewed_products': most_viewed_products,
        'wa_clicks': wa_clicks,
        'total_enquiries': total_enquiries,
        'confirmed_enquiries': confirmed_enquiries,
        'new_arrivals_engagement': new_arrivals_engagement,
        'total_products': Product.objects.filter(is_active=True).count(),
        'total_patrons': CustomerStampCard.objects.count(),
        'unread_inquiries': ContactInquiry.objects.filter(is_read=False).count(),
        'recent_enquiries': wa_qs.select_related('product')[:5],
        'recent_cards': CustomerStampCard.objects.order_by('-updated_at')[:5],
        'chart_labels_json': json.dumps(chart_labels),
        'chart_views_json': json.dumps(chart_views),
        'chart_visitors_json': json.dumps(chart_visitors),
        'chart_wa_json': json.dumps(chart_wa),
    }
    return render(request, 'dashboard/overview.html', context)


@staff_required
def dashboard_analytics_traffic(request):
    """Section 2: Website Traffic Analytics with 5 Chart.js charts."""
    dr = parse_date_range(request)
    pv_qs = PageViewEvent.objects.filter(created_at__range=(dr['start_dt'], dr['end_dt']))

    total_views = pv_qs.count()
    unique_visitors = pv_qs.values('visitor_id').distinct().count()
    returning_visitors = pv_qs.filter(is_returning=True).values('visitor_id').distinct().count()
    new_visitors = max(0, unique_visitors - returning_visitors)

    top_pages = list(pv_qs.values('path').annotate(views=Count('id')).order_by('-views')[:10])
    traffic_sources = list(pv_qs.values('traffic_source').annotate(count=Count('id')).order_by('-count')[:8])
    top_referrers = list(pv_qs.exclude(referrer='').values('referrer').annotate(count=Count('id')).order_by('-count')[:8])
    devices = list(pv_qs.values('device_type').annotate(count=Count('id')).order_by('-count'))
    countries = list(pv_qs.values('country').annotate(count=Count('id')).order_by('-count')[:8])

    daily = list(
        pv_qs.annotate(day=TruncDate('created_at'))
        .values('day')
        .annotate(views=Count('id'), visitors=Count('visitor_id', distinct=True))
        .order_by('day')
    )

    context = {
        'active_tab': 'traffic',
        'dr': dr,
        'total_views': total_views,
        'unique_visitors': unique_visitors,
        'new_visitors': new_visitors,
        'returning_visitors': returning_visitors,
        'top_pages': top_pages,
        'traffic_sources': traffic_sources,
        'top_referrers': top_referrers,
        'devices': devices,
        'countries': countries,
        'chart_labels_json': json.dumps([d['day'].strftime('%b %d') for d in daily]),
        'chart_views_json': json.dumps([d['views'] for d in daily]),
        'chart_visitors_json': json.dumps([d['visitors'] for d in daily]),
        'source_labels_json': json.dumps([s['traffic_source'] for s in traffic_sources]),
        'source_counts_json': json.dumps([s['count'] for s in traffic_sources]),
        'device_labels_json': json.dumps([d['device_type'].title() for d in devices]),
        'device_counts_json': json.dumps([d['count'] for d in devices]),
    }
    return render(request, 'dashboard/analytics_traffic.html', context)


@staff_required
def dashboard_analytics_products(request):
    """Section 3: Product Performance Analytics with Saree/Candle/New/Featured filters."""
    dr = parse_date_range(request)
    segment = request.GET.get('segment', 'all')

    products_qs = Product.objects.filter(is_active=True).select_related('category')
    if segment == 'sarees':
        products_qs = products_qs.filter(category__slug='silk-sarees')
    elif segment == 'candles':
        products_qs = products_qs.filter(category__slug='artisanal-candles')
    elif segment == 'new_arrivals':
        products_qs = products_qs.filter(is_new_arrival=True)
    elif segment == 'featured':
        products_qs = products_qs.filter(is_featured=True)

    pv_qs = PageViewEvent.objects.filter(
        product__in=products_qs,
        created_at__range=(dr['start_dt'], dr['end_dt'])
    )
    wa_qs = WhatsAppEnquiry.objects.filter(
        product__in=products_qs,
        created_at__range=(dr['start_dt'], dr['end_dt'])
    )

    pv_stats = {
        row['product_id']: {'views': row['views'], 'unique_views': row['unique_views']}
        for row in pv_qs.values('product_id').annotate(
            views=Count('id'),
            unique_views=Count('visitor_id', distinct=True)
        )
    }
    wa_stats = {
        row['product_id']: row['clicks']
        for row in wa_qs.values('product_id').annotate(clicks=Count('id'))
    }

    ranking = []
    for p in products_qs:
        st = pv_stats.get(p.id, {'views': 0, 'unique_views': 0})
        clicks = wa_stats.get(p.id, 0)
        ranking.append({
            'product': p,
            'views': st['views'],
            'unique_views': st['unique_views'],
            'wa_clicks': clicks,
            'score': st['views'] + (clicks * 3),
        })
    ranking.sort(key=lambda x: x['score'], reverse=True)

    category_stats = list(
        pv_qs.values('product__category__name')
        .annotate(views=Count('id'))
        .order_by('-views')[:6]
    )

    context = {
        'active_tab': 'product_analytics',
        'dr': dr,
        'segment': segment,
        'ranking': ranking,
        'total_product_views': pv_qs.count(),
        'total_product_wa': wa_qs.count(),
        'category_stats': category_stats,
        'cat_labels_json': json.dumps([c['product__category__name'] or 'Uncategorized' for c in category_stats]),
        'cat_counts_json': json.dumps([c['views'] for c in category_stats]),
    }
    return render(request, 'dashboard/analytics_products.html', context)


@staff_required
def dashboard_whatsapp_enquiries(request):
    """Section 4: WhatsApp Conversion Analytics & Manual Enquiry CRM."""
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'update_status':
            enq = get_object_or_404(WhatsAppEnquiry, pk=request.POST.get('enquiry_id'))
            new_status = request.POST.get('status')
            if new_status in dict(WhatsAppEnquiry.STATUS_CHOICES):
                enq.status = new_status
            enq.customer_name = request.POST.get('customer_name', enq.customer_name).strip()[:120]
            enq.customer_phone = request.POST.get('customer_phone', enq.customer_phone).strip()[:30]
            enq.notes = request.POST.get('notes', enq.notes).strip()
            f_date = request.POST.get('follow_up_date', '').strip()
            if f_date:
                try:
                    enq.follow_up_date = datetime.strptime(f_date, '%Y-%m-%d').date()
                except ValueError:
                    pass
            else:
                enq.follow_up_date = None
            enq.save()
            messages.success(request, f"Enquiry {enq.reference} updated to {enq.get_status_display()}.")
            return redirect('dashboard_whatsapp_enquiries')

        elif action == 'create_manual':
            prod_id = request.POST.get('product_id') or None
            product = Product.objects.filter(pk=prod_id).first() if prod_id else None
            enq = WhatsAppEnquiry.objects.create(
                product=product,
                source='manual',
                status=request.POST.get('status', 'new'),
                customer_name=request.POST.get('customer_name', '').strip()[:120],
                customer_phone=request.POST.get('customer_phone', '').strip()[:30],
                notes=request.POST.get('notes', '').strip(),
            )
            messages.success(request, f"Manual WhatsApp enquiry {enq.reference} recorded.")
            return redirect('dashboard_whatsapp_enquiries')

    dr = parse_date_range(request)
    status_filter = request.GET.get('status', '')
    wa_qs = WhatsAppEnquiry.objects.filter(created_at__range=(dr['start_dt'], dr['end_dt'])).select_related('product', 'product__category')
    if status_filter:
        wa_qs = wa_qs.filter(status=status_filter)

    by_source = list(wa_qs.values('source').annotate(count=Count('id')).order_by('-count'))
    daily = list(
        wa_qs.annotate(day=TruncDate('created_at'))
        .values('day')
        .annotate(clicks=Count('id'))
        .order_by('day')
    )

    context = {
        'active_tab': 'whatsapp_enquiries',
        'dr': dr,
        'status_filter': status_filter,
        'enquiries': wa_qs[:100],
        'total_clicks': wa_qs.count(),
        'confirmed_count': wa_qs.filter(status__in=['confirmed', 'completed']).count(),
        'by_source': by_source,
        'status_choices': WhatsAppEnquiry.STATUS_CHOICES,
        'products': Product.objects.filter(is_active=True).order_by('name'),
        'chart_labels_json': json.dumps([d['day'].strftime('%b %d') for d in daily]),
        'chart_clicks_json': json.dumps([d['clicks'] for d in daily]),
        'unread_inquiries': ContactInquiry.objects.filter(is_read=False).count(),
    }
    return render(request, 'dashboard/whatsapp_enquiries.html', context)


@staff_required
def dashboard_stamp_card_detail(request, pk):
    """
    Section 6: Privilege Stamp Card Detail — Secure Stamp Issuance, Correction & Redemption.
    Uses atomic DB transactions and prevents duplicate transaction_ref / duplicate rewards.
    """
    card = get_object_or_404(CustomerStampCard, pk=pk)
    rewards = StampReward.objects.filter(is_active=True, stamp_number__lte=5).order_by('stamp_number')
    final_reward = rewards.filter(stamp_number=5).first()

    if request.method == 'POST':
        action = request.POST.get('action')
        reason = request.POST.get('reason', '').strip()
        tx_ref = request.POST.get('transaction_ref', '').strip()

        if action == 'issue_stamp':
            if not reason:
                messages.error(request, "Please provide a reason for issuing this stamp.")
                return redirect('dashboard_stamp_card_detail', pk=card.pk)
            if card.current_stamps >= 5:
                messages.warning(request, "This card has already completed all 5 stamps. Please redeem or reset before issuing new stamps.")
                return redirect('dashboard_stamp_card_detail', pk=card.pk)
            with transaction.atomic():
                if tx_ref and StampAuditLog.objects.filter(card=card, transaction_ref=tx_ref).exists():
                    messages.error(request, f"Duplicate prevented: Transaction reference '{tx_ref}' was already stamped on this card.")
                    return redirect('dashboard_stamp_card_detail', pk=card.pk)
                card.add_stamp(count=1, staff_note=f"Issued by {request.user.username}: {reason}")
                StampAuditLog.objects.create(
                    card=card,
                    action='issue',
                    stamps_delta=1,
                    stamps_after=card.current_stamps,
                    reason=reason,
                    transaction_ref=tx_ref,
                    staff_user=request.user,
                )
            messages.success(request, f"Stamp issued to {card.customer_name} ({card.current_stamps}/5).")
            return redirect('dashboard_stamp_card_detail', pk=card.pk)

        elif action == 'correct_stamp':
            if not reason:
                messages.error(request, "An audit reason is required for authorized stamp corrections.")
                return redirect('dashboard_stamp_card_detail', pk=card.pk)
            if card.current_stamps <= 0:
                messages.warning(request, "Card already has 0 stamps.")
                return redirect('dashboard_stamp_card_detail', pk=card.pk)
            with transaction.atomic():
                card.remove_stamp(count=1)
                StampAuditLog.objects.create(
                    card=card,
                    action='correct',
                    stamps_delta=-1,
                    stamps_after=card.current_stamps,
                    reason=reason,
                    transaction_ref=tx_ref,
                    staff_user=request.user,
                )
            messages.info(request, f"Authorized correction logged for {card.customer_name} ({card.current_stamps}/5).")
            return redirect('dashboard_stamp_card_detail', pk=card.pk)

        elif action == 'redeem_reward':
            if card.current_stamps < 5 or not final_reward:
                messages.error(request, "Reward can only be redeemed after completing Stamp 5.")
                return redirect('dashboard_stamp_card_detail', pk=card.pk)
            cycle = max(1, card.cards_completed)
            with transaction.atomic():
                if StampRedemption.objects.filter(card=card, reward=final_reward, cycle_number=cycle, status='redeemed').exists():
                    messages.error(request, "Duplicate reward prevented: This cycle's Stamp 5 reward has already been redeemed.")
                    return redirect('dashboard_stamp_card_detail', pk=card.pk)
                redemption = StampRedemption.objects.create(
                    card=card,
                    reward=final_reward,
                    cycle_number=cycle,
                    status='redeemed',
                    redeemed_by=request.user,
                    is_delivered=True,
                    notes=reason or "Handed over at Mithila Sutra Atelier",
                )
                card.status = 'redeemed'
                card.save(update_fields=['status'])
                StampAuditLog.objects.create(
                    card=card,
                    action='redeem',
                    stamps_delta=0,
                    stamps_after=card.current_stamps,
                    reason=f"Reward redeemed ({redemption.redemption_code}): {reason or final_reward.title}",
                    staff_user=request.user,
                )
            messages.success(request, f"Reward redeemed! Reference: {redemption.redemption_code}")
            return redirect('dashboard_stamp_card_detail', pk=card.pk)

    context = {
        'active_tab': 'stamp_privilege',
        'card': card,
        'rewards': rewards,
        'final_reward': final_reward,
        'audit_logs': card.audit_logs.select_related('staff_user')[:30],
        'redemptions': card.redemptions.select_related('reward', 'redeemed_by')[:15],
    }
    return render(request, 'dashboard/stamp_card_detail.html', context)


@staff_required
def dashboard_rewards(request):
    """Section 8: Reward Management — Stamp 5 physical reward & redemption approvals."""
    final_reward = StampReward.objects.filter(stamp_number=5).first()
    eligible_cards = CustomerStampCard.objects.filter(current_stamps__gte=5).exclude(status='redeemed').order_by('-updated_at')
    redemptions = StampRedemption.objects.select_related('card', 'reward', 'redeemed_by').order_by('-redeemed_at')[:50]

    context = {
        'active_tab': 'rewards',
        'final_reward': final_reward,
        'eligible_cards': eligible_cards,
        'redemptions': redemptions,
    }
    return render(request, 'dashboard/rewards_management.html', context)


@staff_required
def dashboard_analytics_loyalty(request):
    """Section 9: Loyalty Analytics — Stamp distribution, completion rate, redemptions."""
    total_members = CustomerStampCard.objects.count()
    active_members = CustomerStampCard.objects.filter(status__in=['active', 'completed']).count()
    stamp_counts = {
        i: CustomerStampCard.objects.filter(current_stamps=i).count()
        for i in range(1, 6)
    }
    completed_5 = stamp_counts[5]
    rewards_redeemed = StampRedemption.objects.filter(status='redeemed').count()
    rewards_available = CustomerStampCard.objects.filter(current_stamps__gte=5).exclude(status='redeemed').count()
    completion_rate = round((completed_5 / total_members) * 100, 1) if total_members else 0.0

    monthly_growth = list(
        CustomerStampCard.objects.annotate(month=TruncMonth('created_at'))
        .values('month')
        .annotate(count=Count('id'))
        .order_by('month')
    )

    context = {
        'active_tab': 'loyalty_analytics',
        'total_members': total_members,
        'active_members': active_members,
        'stamp_counts': stamp_counts,
        'completed_5': completed_5,
        'rewards_available': rewards_available,
        'rewards_redeemed': rewards_redeemed,
        'completion_rate': completion_rate,
        'stamp_dist_json': json.dumps([stamp_counts[i] for i in range(1, 6)]),
        'growth_labels_json': json.dumps([m['month'].strftime('%b %Y') for m in monthly_growth]),
        'growth_counts_json': json.dumps([m['count'] for m in monthly_growth]),
    }
    return render(request, 'dashboard/analytics_loyalty.html', context)


@staff_required
def dashboard_reports(request):
    """Section 10: Business Performance Reports with CSV Export & Print/PDF."""
    dr = parse_date_range(request)
    pv_qs = PageViewEvent.objects.filter(created_at__range=(dr['start_dt'], dr['end_dt']))
    wa_qs = WhatsAppEnquiry.objects.filter(created_at__range=(dr['start_dt'], dr['end_dt']))

    top_products = list(
        pv_qs.filter(product__isnull=False)
        .values('product__name', 'product__category__name', 'product__is_new_arrival')
        .annotate(views=Count('id'))
        .order_by('-views')[:15]
    )
    top_categories = list(
        pv_qs.filter(product__category__isnull=False)
        .values('product__category__name')
        .annotate(views=Count('id'))
        .order_by('-views')[:10]
    )
    campaigns = list(
        pv_qs.exclude(utm_campaign='')
        .values('utm_campaign')
        .annotate(views=Count('id'), visitors=Count('visitor_id', distinct=True))
        .order_by('-views')[:10]
    )
    repeat_enquiries = list(
        wa_qs.exclude(visitor_id='')
        .values('visitor_id')
        .annotate(total=Count('id'))
        .filter(total__gt=1)
        .order_by('-total')[:10]
    )

    if request.GET.get('export') == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="mithila-sutra-report-{dr["start_date"]}-to-{dr["end_date"]}.csv"'
        writer = csv.writer(response)
        writer.writerow(['Mithila Sutra Business Performance Report', f"{dr['start_date']} to {dr['end_date']}"])
        writer.writerow([])
        writer.writerow(['Top Products', 'Category', 'New Arrival', 'Views'])
        for row in top_products:
            writer.writerow([row['product__name'], row['product__category__name'], row['product__is_new_arrival'], row['views']])
        writer.writerow([])
        writer.writerow(['WhatsApp Enquiry Reference', 'Product', 'Source', 'Status', 'Date'])
        for e in wa_qs.select_related('product')[:200]:
            writer.writerow([e.reference, e.product.name if e.product else '-', e.get_source_display(), e.get_status_display(), e.created_at.strftime('%Y-%m-%d %H:%M')])
        return response

    context = {
        'active_tab': 'reports',
        'dr': dr,
        'top_products': top_products,
        'top_categories': top_categories,
        'campaigns': campaigns,
        'repeat_enquiries_count': len(repeat_enquiries),
        'total_wa': wa_qs.count(),
        'confirmed_wa': wa_qs.filter(status__in=['confirmed', 'completed']).count(),
        'new_arrival_views': pv_qs.filter(product__is_new_arrival=True).count(),
    }
    return render(request, 'dashboard/reports.html', context)
