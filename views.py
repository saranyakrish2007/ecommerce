from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .cart import (
    FREE_SHIPPING_THRESHOLD,
    add_product_to_cart,
    calculate_shipping,
    get_cart_readonly,
    get_or_create_cart,
    merge_session_cart_into_user,
)
from .forms import CheckoutForm, UserLoginForm, UserRegistrationForm
from .models import CartItem, Category, Order, OrderItem, Product


def _wants_json(request) -> bool:
    return (
        request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        or 'application/json' in request.headers.get('Accept', '')
    )


def product_list(request):
    """Display filterable, searchable, and sortable product catalog."""
    categories = Category.objects.all()
    products = Product.objects.filter(is_active=True).select_related('category')

    active_category_slug = request.GET.get('category', '').strip()
    active_category = None
    if active_category_slug:
        active_category = get_object_or_404(Category, slug=active_category_slug)
        products = products.filter(category=active_category)

    query = request.GET.get('q', '').strip()
    if query:
        products = products.filter(
            Q(name__icontains=query)
            | Q(short_description__icontains=query)
            | Q(description__icontains=query)
            | Q(category__name__icontains=query)
        )

    sort = request.GET.get('sort', 'featured').strip()
    sort_map = {
        'featured': ('-created_at', 'name'),
        'price_asc': ('price', 'name'),
        'price_desc': ('-price', 'name'),
        'newest': ('-created_at',),
        'name': ('name',),
    }
    products = products.order_by(*sort_map.get(sort, sort_map['featured']))

    context = {
        'categories': categories,
        'products': products,
        'active_category': active_category,
        'query': query,
        'sort': sort,
    }
    return render(request, 'store/product_list.html', context)


def product_detail(request, slug):
    """Display full product specifications, stock status, and related goods."""
    product = get_object_or_404(
        Product.objects.select_related('category'),
        slug=slug,
        is_active=True,
    )
    related_products = (
        Product.objects.filter(category=product.category, is_active=True)
        .exclude(pk=product.pk)
        .order_by('name')[:4]
    )
    return render(
        request,
        'store/product_detail.html',
        {'product': product, 'related_products': related_products},
    )


def cart_detail(request):
    """Render shopping cart items, subtotal, shipping progress, and totals."""
    cart = get_cart_readonly(request)
    items = list(cart.items.select_related('product', 'product__category')) if cart else []
    subtotal = cart.subtotal if cart else Decimal('0.00')
    shipping = calculate_shipping(subtotal)
    total = subtotal + shipping
    amount_to_free_shipping = max(Decimal('0.00'), FREE_SHIPPING_THRESHOLD - subtotal)
    progress_pct = (
        min(100, int((subtotal / FREE_SHIPPING_THRESHOLD) * 100))
        if subtotal > 0
        else 0
    )

    return render(
        request,
        'store/cart.html',
        {
            'cart': cart,
            'items': items,
            'subtotal': subtotal,
            'shipping': shipping,
            'total': total,
            'amount_to_free_shipping': amount_to_free_shipping,
            'progress_pct': progress_pct,
        },
    )


@require_POST
def cart_add(request, product_id):
    """Add a product to the persistent cart (supports AJAX JSON and form POST)."""
    product = get_object_or_404(Product, pk=product_id, is_active=True)
    try:
        quantity = int(request.POST.get('quantity', 1))
    except (TypeError, ValueError):
        quantity = 1

    cart = get_or_create_cart(request)
    item, clamped, error = add_product_to_cart(cart, product, quantity)

    if error:
        if _wants_json(request):
            return JsonResponse({'ok': False, 'message': error}, status=400)
        messages.error(request, error)
        return redirect(request.POST.get('next') or product.get_absolute_url())

    msg = f'Added {product.name} to your cart.'
    if clamped:
        msg = f'Adjusted {product.name} to maximum available stock ({product.stock}).'

    if _wants_json(request):
        subtotal = cart.subtotal
        shipping = calculate_shipping(subtotal)
        return JsonResponse({
            'ok': True,
            'message': msg,
            'cart_count': cart.total_items,
            'subtotal': f'{subtotal:.2f}',
            'shipping': f'{shipping:.2f}',
            'total': f'{(subtotal + shipping):.2f}',
            'item_quantity': item.quantity,
            'line_total': f'{item.line_total:.2f}',
        })

    messages.success(request, msg)
    return redirect(request.POST.get('next') or 'store:cart_detail')


@require_POST
def cart_update(request, item_id):
    """Update item quantity or delete item when quantity is <= 0."""
    cart = get_or_create_cart(request)
    item = get_object_or_404(CartItem, pk=item_id, cart=cart)

    try:
        quantity = int(request.POST.get('quantity', 1))
    except (TypeError, ValueError):
        quantity = item.quantity

    removed = False
    clamped = False
    if quantity <= 0:
        product_name = item.product.name
        item.delete()
        removed = True
        msg = f'Removed {product_name} from your cart.'
    elif item.product.stock <= 0:
        product_name = item.product.name
        item.delete()
        removed = True
        msg = f'{product_name} is out of stock and was removed.'
    else:
        clamped = quantity > item.product.stock
        item.quantity = min(quantity, item.product.stock)
        item.save(update_fields=['quantity'])
        msg = (
            f'Updated {item.product.name} to max available stock ({item.product.stock}).'
            if clamped
            else f'Updated {item.product.name} quantity to {item.quantity}.'
        )

    if _wants_json(request):
        subtotal = cart.subtotal
        shipping = calculate_shipping(subtotal)
        return JsonResponse({
            'ok': True,
            'message': msg,
            'removed': removed,
            'clamped': clamped,
            'cart_count': cart.total_items,
            'subtotal': f'{subtotal:.2f}',
            'shipping': f'{shipping:.2f}',
            'total': f'{(subtotal + shipping):.2f}',
            'item_quantity': 0 if removed else item.quantity,
            'line_total': '0.00' if removed else f'{item.line_total:.2f}',
        })

    messages.info(request, msg)
    return redirect('store:cart_detail')


@require_POST
def cart_remove(request, item_id):
    """Remove an item line from the shopping cart."""
    cart = get_or_create_cart(request)
    item = get_object_or_404(CartItem, pk=item_id, cart=cart)
    product_name = item.product.name
    item.delete()

    msg = f'Removed {product_name} from your cart.'
    if _wants_json(request):
        subtotal = cart.subtotal
        shipping = calculate_shipping(subtotal)
        return JsonResponse({
            'ok': True,
            'message': msg,
            'cart_count': cart.total_items,
            'subtotal': f'{subtotal:.2f}',
            'shipping': f'{shipping:.2f}',
            'total': f'{(subtotal + shipping):.2f}',
        })

    messages.info(request, msg)
    return redirect('store:cart_detail')


def checkout(request):
    """Validate shipping details and atomically convert cart items into an Order."""
    cart = get_cart_readonly(request)
    items = list(cart.items.select_related('product')) if cart else []
    if not items:
        messages.warning(request, 'Your cart is empty. Add items before checking out.')
        return redirect('store:product_list')

    subtotal = cart.subtotal
    shipping = calculate_shipping(subtotal)
    total = subtotal + shipping

    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    locked_items = list(
                        CartItem.objects.select_for_update()
                        .filter(cart=cart)
                        .select_related('product')
                    )
                    if not locked_items:
                        raise ValueError('Your cart is empty.')

                    product_ids = [ci.product_id for ci in locked_items]
                    locked_products = {
                        p.pk: p
                        for p in Product.objects.select_for_update().filter(pk__in=product_ids)
                    }

                    order_subtotal = Decimal('0.00')
                    for ci in locked_items:
                        product = locked_products[ci.product_id]
                        if not product.is_active or product.stock < ci.quantity:
                            raise ValueError(
                                f'Insufficient stock for "{product.name}". '
                                f'Available: {product.stock}.'
                            )
                        order_subtotal += product.price * ci.quantity

                    order_shipping = calculate_shipping(order_subtotal)
                    order_total = order_subtotal + order_shipping

                    order = form.save(commit=False)
                    if request.user.is_authenticated:
                        order.user = request.user
                    order.subtotal = order_subtotal
                    order.shipping_cost = order_shipping
                    order.total_amount = order_total
                    order.save()

                    for ci in locked_items:
                        product = locked_products[ci.product_id]
                        OrderItem.objects.create(
                            order=order,
                            product=product,
                            product_name=product.name,
                            unit_price=product.price,
                            quantity=ci.quantity,
                        )
                        product.stock -= ci.quantity
                        product.save(update_fields=['stock'])

                    cart.items.all().delete()
                    request.session['last_order_number'] = order.order_number
            except ValueError as exc:
                messages.error(request, str(exc))
                return redirect('store:cart_detail')

            messages.success(
                request,
                f'Order {order.order_number} has been placed successfully!',
            )
            return redirect('store:order_confirmation', order_number=order.order_number)
    else:
        initial = {}
        if request.user.is_authenticated:
            initial['full_name'] = request.user.get_full_name() or request.user.username
            initial['email'] = request.user.email
        form = CheckoutForm(initial=initial)

    return render(
        request,
        'store/checkout.html',
        {
            'form': form,
            'items': items,
            'subtotal': subtotal,
            'shipping': shipping,
            'total': total,
        },
    )


def order_confirmation(request, order_number):
    """Display order receipt for the owner or active checkout session."""
    order = get_object_or_404(
        Order.objects.prefetch_related('items__product'),
        order_number=order_number,
    )
    is_owner = request.user.is_authenticated and order.user_id == request.user.id
    is_recent_session = request.session.get('last_order_number') == order_number
    if not (is_owner or is_recent_session or request.user.is_staff):
        raise Http404('Order not found.')

    return render(request, 'store/order_confirmation.html', {'order': order})


@login_required
def order_history(request):
    """Show past orders for the logged-in customer."""
    orders = (
        Order.objects.filter(user=request.user)
        .prefetch_related('items')
        .order_by('-created_at')
    )
    return render(request, 'store/order_history.html', {'orders': orders})


def register_view(request):
    """Register a new customer account and preserve any existing session cart."""
    if request.user.is_authenticated:
        return redirect('store:product_list')

    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            old_session_key = request.session.session_key
            user = form.save()
            login(request, user)
            merge_session_cart_into_user(old_session_key, user)
            messages.success(request, f'Welcome, {user.first_name or user.username}!')
            return redirect(request.POST.get('next') or reverse('store:product_list'))
    else:
        form = UserRegistrationForm()

    return render(request, 'store/register.html', {'form': form})


def login_view(request):
    """Log in an existing customer and merge any anonymous session cart."""
    if request.user.is_authenticated:
        return redirect('store:product_list')

    if request.method == 'POST':
        old_session_key = request.session.session_key
        form = UserLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            merge_session_cart_into_user(old_session_key, user)
            messages.success(request, f'Welcome back, {user.first_name or user.username}!')
            next_url = request.POST.get('next') or request.GET.get('next')
            return redirect(next_url or reverse('store:product_list'))
    else:
        form = UserLoginForm(request)

    return render(
        request,
        'store/login.html',
        {'form': form, 'next': request.GET.get('next', '')},
    )


@require_POST
def logout_view(request):
    """Log out the current user via POST."""
    logout(request)
    messages.info(request, 'You have been signed out.')
    return redirect('store:product_list')
