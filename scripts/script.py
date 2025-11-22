import os
import glob

def collect_project_code(output_file='project_code.txt'):
    # Игнорируемые папки и файлы
    ignore_dirs = {'__pycache__', 'venv', '.git', 'migrations', 'static', 'templates'}
    ignore_files = {'.env', '.env.example', '.env.test', '.gitignore', 
                   'dev_business_management.db', 'test_business_management.db'}
    
    # Расширения файлов с кодом
    code_extensions = {'.py', '.html', '.css', '.js', '.txt', '.md', '.ini', '.yml', '.yaml'}
    
    with open(output_file, 'w', encoding='utf-8') as outfile:
        for root, dirs, files in os.walk('.'):
            # Игнорируем папки
            dirs[:] = [d for d in dirs if d not in ignore_dirs]
            
            for file in files:
                file_path = os.path.join(root, file)
                _, ext = os.path.splitext(file)
                
                # Пропускаем игнорируемые файлы и бинарные файлы
                if (file in ignore_files or 
                    not any(ext == code_ext for code_ext in code_extensions)):
                    continue
                
                try:
                    # Записываем разделитель с именем файла
                    outfile.write(f'\n{"="*80}\n')
                    outfile.write(f'ФАЙЛ: {file_path}\n')
                    outfile.write(f'{"="*80}\n\n')
                    
                    # Читаем и записываем содержимое файла
                    with open(file_path, 'r', encoding='utf-8') as infile:
                        content = infile.read()
                        outfile.write(content)
                        outfile.write('\n')
                        
                except Exception as e:
                    print(f'Ошибка при чтении файла {file_path}: {e}')

if __name__ == '__main__':
    collect_project_code()
    print('Весь код проекта записан в файл project_code.txt')