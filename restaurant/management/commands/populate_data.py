from django.core.management.base import BaseCommand
from restaurant.models import RestaurantInfo, Table, MenuCategory, MenuItem, AboutPageContent
from users.models import User

class Command(BaseCommand):
    help = "Создает начальные данные для ресторана"

    def handle(self, *args, **options):
        self.stdout.write("Создание начальных данных...")

        # Создаем информацию о ресторане
        if not RestaurantInfo.objects.exists():
            RestaurantInfo.objects.create(
                name='Ресторан "Гурман"',
                description=(
                    'Ресторан "Гурман" — это уникальное сочетание элегантной атмосферы, '
                    "изысканной кухни и безупречного сервиса. Наши шеф-повара создают "
                    "настоящие произведения искусства из свежих продуктов. "
                    "Искусство вкуса и гастрономических наслаждений. "
                    "Мы создаем незабываемые моменты для наших гостей."
                ),
                address="г. Москва, ул. Тверская, д. 10",
                phone="+7 (495) 123-45-67",
                email="info@gourmet.ru",
                opening_hours="12:00 - 23:00",
                hero_title="Искусство вкуса в каждом блюде",
                hero_subtitle=(
                    'Ресторан "Гурман" — это место, где встречаются традиции и '
                    "инновации, создавая неповторимую гастрономическую симфонию."
                ),
                about_title="О нашем ресторане",
                feature_1_title="Свежие ингредиенты",
                feature_1_text="Только отборные продукты от проверенных поставщиков",
                feature_2_title="Авторские коктейли",
                feature_2_text="Уникальные напитки от нашего бармена",
                feature_3_title="Живая музыка",
                feature_3_text="По пятницам и субботам выступают музыканты",
                feature_4_title="Особые события",
                feature_4_text="Организация банкетов и торжеств",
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
                    MenuItem.objects.create(
                        name="Брускетта с томатами",
                        category=category,
                        description="Хрустящий хлеб с томатами",
                        price=450,
                        weight="150г",
                    )

                elif category.name == "Основные блюда":
                    MenuItem.objects.create(
                        name="Стейк Рибай",
                        category=category,
                        description="Говяжий стейк",
                        price=1850,
                        weight="300г",
                    )

                elif category.name == "Десерты":
                    MenuItem.objects.create(
                        name="Тирамису",
                        category=category,
                        description="Итальянский десерт",
                        price=550,
                        weight="180г",
                    )

                elif category.name == "Напитки":
                    MenuItem.objects.create(
                        name="Домашний лимонад",
                        category=category,
                        description="Лимонад с мятой",
                        price=350,
                        weight="350мл",
                    )

            self.stdout.write(self.style.SUCCESS("Меню создано"))

        # Создаем контент страницы 'О ресторане', если его нет
        if not AboutPageContent.objects.exists():
            AboutPageContent.objects.create(
                history_title="История ресторана",
                history_text=(
                    "Ресторан 'Гурман' был основан в 2010 году и с тех пор стал "
                    "символом высокой кухни и качественного сервиса. Мы открыли "
                    "наш ресторан, чтобы создать уникальное место, где каждый гость "
                    "может насладиться гастрономическими произведениями искусства."
                ),
                mission_title="Миссия и ценности",
                mission_text=(
                    "Наша миссия — это создание непревзойденного опыта для наших гостей, "
                    "объединяя традиции с инновациями в гастрономии. Мы ценим качество, "
                    "свежесть и внимание к каждому гостю."
                ),
                team_title="Наша команда",
                team_text=(
                    "В команде 'Гурмана' работают профессионалы своего дела, от шеф-поваров до "
                    "обслуживающего персонала. Мы стремимся предоставить лучшие услуги, и каждый "
                    "наш сотрудник — это важная часть нашего успеха."
                ),
            )
            self.stdout.write(self.style.SUCCESS("Контент страницы 'О ресторане' создан"))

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
