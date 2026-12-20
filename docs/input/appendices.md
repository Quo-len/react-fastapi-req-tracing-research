# ДОДАТОК А – СТРУКТУРА ТАБЛИЦЬ БАЗИ ДАНИХ СЕРЕДОВИЩА ТРАСУВАННЯ ВИМОГ

Таблиця А.1 – Структура таблиці requirements (вимога)

| Поле | Тип | Обмеження | Призначення |
| --- | --- | --- | --- |
| id | VARCHAR | PK | Ідентифікатор UUID |
| project_id | VARCHAR | NOT NULL, FK → projects | Проєкт, якому належить вимога |
| custom_id | VARCHAR | NOT NULL | Ідентифікатор зі специфікації, наприклад REQ-S-13 |
| text | TEXT | NOT NULL | Текст вимоги |
| file_name | VARCHAR | NOT NULL | Файл, з якого імпортовано вимогу |
| component | VARCHAR | NULL | Компонент для компонентного послаблення |
| category, priority | VARCHAR | NULL | Категорія та пріоритет вимоги |
| structured_data | TEXT | NULL | Поля AOC і RAE у форматі JSON |
| version | VARCHAR | NULL | Номер редакції вимоги |
| previous_snapshot | TEXT | NULL | Попередня редакція для аналізу модифікації |
| created_at, updated_at | TIMESTAMP | NULL | Час створення та останньої зміни |

Таблиця А.2 – Структура таблиці links (зв’язок)

| Поле | Тип | Обмеження | Призначення |
| --- | --- | --- | --- |
| id | VARCHAR | PK | Ідентифікатор UUID |
| source_id, target_id | VARCHAR | NOT NULL, FK → requirements | Вимоги-джерело та ціль |
| similarity_score | FLOAT | NOT NULL | Оцінка близькості пари |
| method | VARCHAR | NOT NULL | Метод трасування або Manual |
| is_manual, is_applied | BOOLEAN | NULL | Ознаки ручного й застосованого зв’язку |
| tracing_run_id | VARCHAR | NULL, FK → tracing_runs | Запуск; порожній для ручного зв’язку еталона |
| project_id | VARCHAR | NOT NULL, FK → projects | Проєкт (денормалізація з підрозділу 3.3.3) |

Продовження додатка А

Таблиця А.3 – Структура таблиці projects (проєкт)

| Поле | Тип | Обмеження | Призначення |
| --- | --- | --- | --- |
| id | VARCHAR | PK | Ідентифікатор UUID |
| name | VARCHAR | NOT NULL | Назва проєкту |
| description | VARCHAR | NULL | Опис проєкту |
| created_at | TIMESTAMP | NULL | Час створення |

Таблиця А.4 – Структура таблиці tracing_runs (запуск трасування)

| Поле | Тип | Обмеження | Призначення |
| --- | --- | --- | --- |
| id | VARCHAR | PK | Ідентифікатор UUID |
| project_id | VARCHAR | NOT NULL, FK → projects | Проєкт, у якому виконано запуск |
| name | VARCHAR | NULL | Назва запуску |
| method | VARCHAR | NOT NULL | Метод трасування |
| threshold, alpha | FLOAT | threshold NOT NULL, alpha NULL | Поріг $\tau$ і баланс $\alpha$ |
| execution_time | FLOAT | NOT NULL | Час обчислення |
| link_count | INTEGER | NULL | Кількість кандидатних зв’язків |
| tp, fp, fn, tn | INTEGER | NULL | Матриця помилок за наявності еталона |
| precision, recall, f1, fdr | FLOAT | NULL | Метрики за формулами (1.1)–(1.4) |
| is_outdated | BOOLEAN | NULL | Ознака застарілості після зміни вимог |
| feedback | TEXT | NULL | Примітка аналітика |
| created_at | TIMESTAMP | NULL | Час запуску |

Продовження додатка А

Таблиця А.5 – Структура таблиці runs (запуск стенда)

| Поле | Тип | Обмеження | Призначення |
| --- | --- | --- | --- |
| id | VARCHAR | PK | Ідентифікатор UUID |
| batch_id | VARCHAR | NULL | Група методів одного запуску стенда |
| dataset, mode, method | VARCHAR | NOT NULL | Набір вимог, режим і метод |
| alpha, tau | FLOAT | alpha NULL, tau NOT NULL | Баланс $\alpha$ і поріг $\tau$ |
| tau_source, model_name | VARCHAR | NULL | Спосіб вибору порогу та модель SBERT |
| metrics | TEXT | NOT NULL | Метрики у форматі JSON |
| runtime_ms | FLOAT | NOT NULL | Час обчислення, мс |
| n_links | INTEGER | NOT NULL | Кількість кандидатних зв’язків |
| created_at | TIMESTAMP | NULL | Час запуску |

# ДОДАТОК Б – ПОСИЛАННЯ НА GIT-РЕПОЗИТОРІЙ З ВИХІДНИМ КОДОМ ІНСТРУМЕНТАЛЬНОГО СЕРЕДОВИЩА ДЛЯ АВТОМАТИЗОВАНОГО ТРАСУВАННЯ ВИМОГ ДО ПРОГРАМНОГО ЗАСТОСУНКУ

У додатку наведено адресу Git-репозиторію з вихідним кодом розробленого інструментального середовища для автоматизованого трасування вимог до програмного застосунку.

Адреса репозиторію: https://github.com/Quo-len/react-fastapi-req-tracing-research
