from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from store.models import Cart, CartItem, Category, Order, Product


class StoreEcommerceTests(TestCase):
    def setUp(self):
        self.cat_kitchen = Category.objects.create(
            name='Kitchen & Coffee',
            slug='kitchen-coffee',
        )
        self.cat_desk = Category.objects.create(
            name='Desk & Workspace',
            slug='desk-workspace',
        )
        self.product_a = Product.objects.create(
            category=self.cat_kitchen,
            name='Stoneware Pour-Over Set',
            slug='stoneware-pour-over-set',
            sku='SKU-A',
            short_description='Handcrafted dripper',
            description='Full ceramic pour-over brewer.',
            price=Decimal('58.00'),
            stock=5,
        )
        self.product_b = Product.objects.create(
            category=self.cat_desk,
            name='Walnut Monitor Stand',
            slug='walnut-monitor-stand',
            sku='SKU-B',
            short_description='Hardwood desk stand',
            description='Solid walnut monitor riser.',
            price=Decimal('118.00'),
            stock=3,
        )
        self.out_of_stock = Product.objects.create(
            category=self.cat_desk,
            name='Sold Out Pen',
            slug='sold-out-pen',
            sku='SKU-C',
            short_description='Brass pen',
            description='Currently unavailable.',
            price=Decimal('25.00'),
            stock=0,
        )

    def test_product_listing_filtering_and_search(self):
        response = self.client.get(reverse('store:product_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Stoneware Pour-Over Set')
        self.assertContains(response, 'Walnut Monitor Stand')

        filtered = self.client.get(reverse('store:product_list'), {'category': 'desk-workspace'})
        self.assertContains(filtered, 'Walnut Monitor Stand')
        self.assertNotContains(filtered, 'Stoneware Pour-Over Set')

        searched = self.client.get(reverse('store:product_list'), {'q': 'Pour-Over'})
        self.assertContains(searched, 'Stoneware Pour-Over Set')
        self.assertNotContains(searched, 'Walnut Monitor Stand')

    def test_product_detail_page(self):
        response = self.client.get(self.product_a.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'SKU-A')
        self.assertContains(response, '$58.00')

    def test_cart_add_update_and_remove_json_and_stock_cap(self):
        add_url = reverse('store:cart_add', args=[self.product_a.id])
        res = self.client.post(
            add_url,
            {'quantity': 2},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data['ok'])
        self.assertEqual(data['cart_count'], 2)
        self.assertEqual(data['subtotal'], '116.00')
        self.assertEqual(data['shipping'], '0.00')

        item = CartItem.objects.get(product=self.product_a)
        update_url = reverse('store:cart_update', args=[item.id])
        res_cap = self.client.post(
            update_url,
            {'quantity': 99},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(res_cap.status_code, 200)
        self.assertEqual(res_cap.json()['item_quantity'], 5)

        remove_url = reverse('store:cart_remove', args=[item.id])
        res_del = self.client.post(remove_url, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(res_del.status_code, 200)
        self.assertEqual(res_del.json()['cart_count'], 0)
        self.assertFalse(CartItem.objects.filter(pk=item.pk).exists())

    def test_cannot_add_out_of_stock_product(self):
        res = self.client.post(
            reverse('store:cart_add', args=[self.out_of_stock.id]),
            {'quantity': 1},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(res.status_code, 400)
        self.assertFalse(res.json()['ok'])

    def test_registration_login_and_cart_merge(self):
        self.client.post(
            reverse('store:cart_add', args=[self.product_a.id]),
            {'quantity': 2},
        )
        reg_res = self.client.post(
            reverse('store:register'),
            {
                'username': 'janedoe',
                'first_name': 'Jane',
                'last_name': 'Doe',
                'email': 'jane@example.com',
                'password1': 'StrongPass123!',
                'password2': 'StrongPass123!',
            },
        )
        self.assertRedirects(reg_res, reverse('store:product_list'))
        user = User.objects.get(username='janedoe')
        user_cart = Cart.objects.get(user=user)
        self.assertEqual(user_cart.total_items, 2)

        self.client.post(reverse('store:logout'))
        login_res = self.client.post(
            reverse('store:login'),
            {'username': 'janedoe', 'password': 'StrongPass123!'},
        )
        self.assertRedirects(login_res, reverse('store:product_list'))

    def test_checkout_processes_order_and_decrements_stock(self):
        user = User.objects.create_user(
            username='buyer',
            email='buyer@example.com',
            password='BuyerPass123!',
            first_name='Sam',
            last_name='Buyer',
        )
        self.client.force_login(user)
        self.client.post(
            reverse('store:cart_add', args=[self.product_a.id]),
            {'quantity': 1},
        )

        checkout_res = self.client.post(
            reverse('store:checkout'),
            {
                'full_name': 'Sam Buyer',
                'email': 'buyer@example.com',
                'phone': '555-0100',
                'address': '42 Pine Street',
                'city': 'Portland',
                'postal_code': '97201',
                'country': 'United States',
                'notes': 'Leave by porch',
            },
        )
        order = Order.objects.get(user=user)
        self.assertRedirects(
            checkout_res,
            reverse('store:order_confirmation', args=[order.order_number]),
        )
        self.assertEqual(order.subtotal, Decimal('58.00'))
        self.assertEqual(order.shipping_cost, Decimal('8.00'))
        self.assertEqual(order.total_amount, Decimal('66.00'))
        self.assertEqual(order.items.count(), 1)

        self.product_a.refresh_from_db()
        self.assertEqual(self.product_a.stock, 4)

        cart = Cart.objects.get(user=user)
        self.assertEqual(cart.total_items, 0)

        history_res = self.client.get(reverse('store:order_history'))
        self.assertEqual(history_res.status_code, 200)
        self.assertContains(history_res, order.order_number)
