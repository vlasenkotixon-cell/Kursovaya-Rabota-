#!/usr/bin/env python
import os
import sys
from pathlib import Path


def main() -> None:
    # Добавляем директорию django_app в sys.path,
    # чтобы Django находил config.settings и apps.content
    django_app_dir = str(Path(__file__).resolve().parent)
    if django_app_dir not in sys.path:
        sys.path.insert(0, django_app_dir)

    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
    from django.core.management import execute_from_command_line
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
