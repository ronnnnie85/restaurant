from django.core.management.base import BaseCommand
from restaurant.models import RestaurantInfo, Table, MenuCategory, MenuItem
from users.models import User


class Command(BaseCommand):
    help = "Создает начальные данные для ресторана"

    def handle(self, *args, **options):
        self.stdout.write("Создание начальных данных...")

        # Создаем информацию о ресторане
        if not RestaurantInfo.objects.exists():
            RestaurantInfo.objects.create(
                name='Ресторан "Гурман"',
                description="Лучший ресторан в городе",
                address="г. Москва, ул. Тверская, д. 10",
                phone="+7 (495) 123-45-67",
                email="info@gourmet.ru",
                opening_hours="12:00 - 23:00",
            )
            self.stdout.write(self.style.SUCCESS("Информация о ресторане создана"))

        # Создаем столики
        if not Table.objects.exists():
            tables_data = [
                {
                    "number": "A1",
                    "capacity": 2,
                    "zone": "main",
                    "min_guests": 1,
                    "max_guests": 2,
                },
                {
                    "number": "A2",
                    "capacity": 2,
                    "zone": "main",
                    "min_guests": 1,
                    "max_guests": 2,
                },
                {
                    "number": "A3",
                    "capacity": 4,
                    "zone": "main",
                    "min_guests": 2,
                    "max_guests": 4,
                },
                {
                    "number": "B1",
                    "capacity": 6,
                    "zone": "terrace",
                    "min_guests": 4,
                    "max_guests": 6,
                },
                {
                    "number": "B2",
                    "capacity": 6,
                    "zone": "terrace",
                    "min_guests": 4,
                    "max_guests": 6,
                },
                {
                    "number": "V1",
                    "capacity": 8,
                    "zone": "vip",
                    "min_guests": 6,
                    "max_guests": 8,
                },
            ]

            for table_data in tables_data:
                Table.objects.create(**table_data)

        # Создаем меню
        if not MenuCategory.objects.exists():
            categories = [
                {"name": "Закуски", "order": 1},
                {"name": "Основные блюда", "order": 2},
                {"name": "Десерты", "order": 3},
                {"name": "Напитки", "order": 4},
            ]

            for cat_data in categories:
                category = MenuCategory.objects.create(**cat_data)

                # Создаем блюда для каждой категории
                if category.name == "Закуски":
                    item = MenuItem.objects.create(
                        name="Брускетта с томатами",
                        category=category,
                        description="Хрустящий хлеб с томатами",
                        price=450,
                        weight="150г",
                    )
                    # Здесь можно добавить загрузку реального изображения
                    # item.image.save('bruschetta.jpg', File(open('/path/to/image.jpg', 'rb')))

                elif category.name == "Основные блюда":
                    item = MenuItem.objects.create(
                        name="Стейк Рибай",
                        category=category,
                        description="Говяжий стейк",
                        price=1850,
                        weight="300г",
                    )

                elif category.name == "Десерты":
                    item = MenuItem.objects.create(
                        name="Тирамису",
                        category=category,
                        description="Итальянский десерт",
                        price=550,
                        weight="180г",
                    )

                elif category.name == "Напитки":
                    item = MenuItem.objects.create(
                        name="Домашний лимонад",
                        category=category,
                        description="Лимонад с мятой",
                        price=350,
                        weight="350мл",
                    )

            self.stdout.write(self.style.SUCCESS("Меню создано"))

        # Создаем суперпользователя
        if not User.objects.filter(is_superuser=True).exists():
            User.objects.create_superuser(
                username="admin",
                email="admin@gourmet.ru",
                password="admin123",
                phone="+7 (999) 123-45-67",
            )
            self.stdout.write(
                self.style.SUCCESS("Суперпользователь создан (admin/admin123)")
            )

        self.stdout.write(self.style.SUCCESS("Все начальные данные успешно созданы!"))
