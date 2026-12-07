from decimal import Decimal

from .models import Cart, CartItem, Product

FREE_SHIPPING_THRESHOLD = Decimal('100.00')
STANDARD_SHIPPING_COST = Decimal('8.00')


def calculate_shipping(subtotal: Decimal) -> Decimal:
    """Return shipping cost: free over threshold or when cart is empty."""
    if subtotal <= Decimal('0.00') or subtotal >= FREE_SHIPPING_THRESHOLD:
        return Decimal('0.00')
    return STANDARD_SHIPPING_COST


def get_cart_readonly(request) -> Cart | None:
    """Fetch the existing cart for the request without creating an empty record."""
    if request.user.is_authenticated:
        return Cart.objects.filter(user=request.user).first()
    session_key = request.session.session_key
    if not session_key:
        return None
    return Cart.objects.filter(session_key=session_key, user__isnull=True).first()


def get_or_create_cart(request) -> Cart:
    """Fetch or create a persistent Cart for the current user or session."""
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        return cart
    if not request.session.session_key:
        request.session.create()
    cart, _ = Cart.objects.get_or_create(
        session_key=request.session.session_key,
        user=None,
    )
    return cart


def merge_session_cart_into_user(session_key: str | None, user) -> None:
    """Merge an anonymous session cart into the authenticated user's cart."""
    if not session_key or not user or not user.is_authenticated:
        return
    anon_cart = Cart.objects.filter(session_key=session_key, user__isnull=True).first()
    if not anon_cart:
        return
    user_cart, _ = Cart.objects.get_or_create(user=user)
    for anon_item in anon_cart.items.select_related('product'):
        product = anon_item.product
        if not product.is_active or product.stock <= 0:
            continue
        existing = CartItem.objects.filter(cart=user_cart, product=product).first()
        if existing:
            existing.quantity = min(existing.quantity + anon_item.quantity, product.stock)
            existing.save(update_fields=['quantity'])
        else:
            CartItem.objects.create(
                cart=user_cart,
                product=product,
                quantity=min(anon_item.quantity, product.stock),
            )
    anon_cart.delete()


def add_product_to_cart(cart: Cart, product: Product, quantity: int = 1):
    """Add quantity of product to cart while respecting available stock."""
    if not product.is_active or product.stock <= 0:
        return None, False, f'"{product.name}" is currently out of stock.'
    quantity = max(1, quantity)
    item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        defaults={'quantity': min(quantity, product.stock)},
    )
    clamped = False
    if created:
        clamped = quantity > product.stock
    else:
        desired = item.quantity + quantity
        clamped = desired > product.stock
        item.quantity = min(desired, product.stock)
        item.save(update_fields=['quantity'])
    return item, clamped, None
