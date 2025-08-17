from flask import Flask, render_template, request, jsonify
import os
import json
from dotenv import load_dotenv
from openai import OpenAI

# Load environment variables
load_dotenv()

app = Flask(__name__)

# Initialize OpenAI client
try:
    api_key = os.getenv('OPENAI_API_KEY')
    if api_key and api_key != 'your_openai_api_key_here':
        client = OpenAI(api_key=api_key)
    else:
        client = None
        print("Warning: OpenAI API key not configured. AI analysis will not work.")
except Exception as e:
    client = None
    print(f"Warning: Could not initialize OpenAI client: {e}")

# Data loading functions
def load_courses():
    """Загрузка всех курсов из файлов"""
    courses = {}
    courses_dir = 'data/courses'
    
    if not os.path.exists(courses_dir):
        return {}
    
    for filename in os.listdir(courses_dir):
        if filename.endswith('.json'):
            try:
                with open(os.path.join(courses_dir, filename), 'r', encoding='utf-8') as f:
                    course_data = json.load(f)
                    courses[course_data['id']] = course_data
            except Exception as e:
                print(f"Error loading course file {filename}: {e}")
    
    return courses

def load_teacher(teacher_id=1):
    """Загрузка данных преподавателя"""
    teacher_file = f'data/teachers/{teacher_id}.json'
    
    if not os.path.exists(teacher_file):
        return None
    
    try:
        with open(teacher_file, 'r', encoding='utf-8') as f:
            teacher_data = json.load(f)
        
        # Загружаем курсы преподавателя
        all_courses = load_courses()
        teacher_courses = []
        
        for course_ref in teacher_data.get('courses', []):
            course_id = course_ref['id']
            if course_id in all_courses:
                course = all_courses[course_id].copy()
                course['completed'] = True  # Курсы в списке преподавателя считаются пройденными
                teacher_courses.append(course)
        
        teacher_data['courses'] = teacher_courses
        return teacher_data
        
    except Exception as e:
        print(f"Error loading teacher file: {e}")
        return None

def load_strategy(strategy_id=1):
    """Загрузка стратегии университета"""
    strategy_file = f'data/strategy/{strategy_id}.json'
    
    if not os.path.exists(strategy_file):
        return None
    
    try:
        with open(strategy_file, 'r', encoding='utf-8') as f:
            strategy_data = json.load(f)
        return strategy_data
        
    except Exception as e:
        print(f"Error loading strategy file: {e}")
        return None

def summarize_strategy(strategy):
    """Суммаризация стратегии университета и выделение ключевых компетенций"""
    
    if not client:
        return {
            "key_competencies": [
                "AI-менеджмент и цифровая трансформация",
                "Международное сотрудничество и партнерство",
                "Предпринимательские компетенции",
                "Инновационные образовательные технологии",
                "Стратегическое планирование и управление изменениями",
                "Научно-исследовательская деятельность",
                "Проектное управление и командная работа"
            ],
            "summary": "Стратегия ИТМО 2025-2036 направлена на создание Импакт-центра - экосистемы, объединяющей образование, науку, предпринимательство и инвестиции. Ключевые направления: лидерство в менеджериальном образовании, AI-менеджмент, международное развитие, инвестиционная деятельность."
        }
    
    prompt = f"""
    Проанализируй стратегию университета ИТМО и выдели ключевые компетенции, которые должны развивать преподаватели.
    
    СТРАТЕГИЯ УНИВЕРСИТЕТА ИТМО (2025-2036):
    {strategy.get('description', '')[:4000]}
    
    ЗАДАЧА:
    1. Создай краткое резюме стратегии (2-3 предложения)
    2. Выдели 7-10 ключевых компетенций, которые преподаватели должны развивать для реализации этой стратегии
    
    Ответ предоставь в формате JSON:
    {{
        "summary": "краткое резюме стратегии",
        "key_competencies": ["список ключевых компетенций"]
    }}
    """
    
    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "Ты эксперт по стратегическому планированию в образовании. Анализируй стратегии университетов и выделяй ключевые компетенции для преподавателей. Отвечай на русском языке."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7
        )
        
        result = json.loads(response.choices[0].message.content)
        return result
        
    except Exception as e:
        return {
            "error": f"Ошибка при суммаризации стратегии: {str(e)}",
            "key_competencies": [],
            "summary": "Анализ стратегии недоступен"
        }

def analyze_teacher_profile(teacher, strategy_summary):
    """Первый этап: анализ профиля преподавателя и определение недостающих компетенций"""
    
    # Получаем названия пройденных курсов
    completed_courses = [course['name'] for course in teacher.get('courses', [])]
    
    if not client:
        return {
            "missing_competencies": [
                "AI-менеджмент и цифровая трансформация",
                "Международное сотрудничество",
                "Предпринимательские компетенции",
                "Стратегическое планирование"
            ],
            "teacher_profile": {
                "strengths": [
                    "Практические навыки работы с данными и Excel",
                    "Навыки личного брендинга и коммуникации",
                    "Понимание принципов качества жизни и эффективности"
                ],
                "development_areas": [
                    "AI-менеджмент и цифровые технологии",
                    "Международное сотрудничество",
                    "Предпринимательские навыки",
                    "Стратегическое управление"
                ],
                "summary": f"Преподаватель {teacher['name']} из {teacher['department']} обладает хорошей базой практических навыков в области работы с данными, личного развития и коммуникации. Для соответствия стратегии ИТМО рекомендуется развитие компетенций в области AI-менеджмента, международного сотрудничества и предпринимательства."
            }
        }
    
    # Формируем промпт для анализа профиля
    prompt = f"""
    Проанализируй профиль преподавателя в контексте ключевых компетенций стратегии ИТМО.
    
    ПРЕПОДАВАТЕЛЬ:
    Имя: {teacher['name']}
    Кафедра: {teacher['department']}
    Пройденные курсы: {', '.join(completed_courses)}
    
    КЛЮЧЕВЫЕ КОМПЕТЕНЦИИ СТРАТЕГИИ ИТМО:
    {', '.join(strategy_summary.get('key_competencies', []))}
    
    КРАТКОЕ ОПИСАНИЕ СТРАТЕГИИ:
    {strategy_summary.get('summary', '')}
    
    ЗАДАЧА:
    1. Проанализируй пройденные курсы преподавателя и определи его текущие компетенции
    2. Сравни с ключевыми компетенциями стратегии ИТМО и определи недостающие
    3. Создай портрет преподавателя с указанием сильных сторон и областей для развития
    
    Ответ предоставь в формате JSON:
    {{
        "missing_competencies": ["список конкретных недостающих компетенций"],
        "teacher_profile": {{
            "strengths": ["сильные стороны преподавателя на основе пройденных курсов"],
            "development_areas": ["области для развития в соответствии со стратегией ИТМО"],
            "summary": "краткое описание профиля преподавателя и ключевых выводов"
        }}
    }}
    """
    
    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "Ты эксперт по анализу компетенций преподавателей в высшем образовании. Анализируй профиль преподавателя в контексте стратегии университета. Отвечай на русском языке."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7
        )
        
        result = json.loads(response.choices[0].message.content)
        return result
        
    except Exception as e:
        return {
            "error": f"Ошибка при анализе профиля: {str(e)}",
            "missing_competencies": [],
            "teacher_profile": {
                "strengths": [],
                "development_areas": [],
                "summary": "Анализ недоступен"
            }
        }

def recommend_courses(teacher_profile_analysis, all_courses):
    """Второй этап: рекомендация курсов на основе анализа профиля"""
    
    if not client:
        # Возвращаем примерные рекомендации
        available_courses = list(all_courses.values())
        return {
            "recommended_courses": available_courses[:3],  # Первые 3 курса как пример
            "recommendations": [
                "Рекомендуется пройти курс по AI для развития цифровых компетенций",
                "Курс по управлению личным брендом поможет в международном сотрудничестве",
                "Курс по качеству жизни улучшит личную эффективность"
            ]
        }
    
    # Формируем список доступных курсов для промпта
    courses_info = []
    for course in all_courses.values():
        courses_info.append(f"ID: {course['id']}, Название: {course['name']}, Описание: {course['description'][:200]}...")
    
    courses_text = '\n'.join(courses_info)
    
    prompt = f"""
    На основе анализа профиля преподавателя подбери наиболее подходящие курсы для развития недостающих компетенций.
    
    АНАЛИЗ ПРОФИЛЯ ПРЕПОДАВАТЕЛЯ:
    Недостающие компетенции: {', '.join(teacher_profile_analysis.get('missing_competencies', []))}
    Области для развития: {', '.join(teacher_profile_analysis.get('teacher_profile', {}).get('development_areas', []))}
    
    ДОСТУПНЫЕ КУРСЫ:
    {courses_text}
    
    ЗАДАЧА:
    1. Выбери 3-5 наиболее подходящих курсов для развития недостающих компетенций
    2. Объясни, почему каждый курс рекомендуется
    3. Расположи курсы в порядке приоритета
    
    Ответ предоставь в формате JSON:
    {{
        "recommended_courses": [
            {{
                "id": "ID курса",
                "name": "название курса",
                "description": "описание курса",
                "reason": "почему этот курс рекомендуется"
            }}
        ],
        "recommendations": ["общие рекомендации по развитию"]
    }}
    """
    
    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "Ты эксперт по подбору образовательных курсов. Рекомендуй курсы на основе анализа компетенций преподавателя. Отвечай на русском языке."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7
        )
        
        result = json.loads(response.choices[0].message.content)
        return result
        
    except Exception as e:
        return {
            "error": f"Ошибка при подборе курсов: {str(e)}",
            "recommended_courses": [],
            "recommendations": []
        }

# Загружаем данные при запуске приложения
teacher_data = load_teacher(1)
strategy_data = load_strategy(1)
all_courses = load_courses()

@app.route('/')
def index():
    """Главная страница приложения"""
    if not teacher_data or not strategy_data:
        return "Ошибка: не удалось загрузить данные преподавателя или стратегии", 500
    
    return render_template('index.html', teacher=teacher_data, strategy=strategy_data)

@app.route('/api/strategy-summary')
def get_strategy_summary():
    """API для получения суммаризации стратегии университета"""
    if not strategy_data:
        return jsonify({"error": "Данные стратегии не найдены"}), 404
    
    strategy_summary = summarize_strategy(strategy_data)
    return jsonify(strategy_summary)

@app.route('/analyze')
def analyze():
    """Анализ профиля преподавателя (первый этап)"""
    if not teacher_data or not strategy_data:
        return jsonify({"error": "Данные не загружены"}), 500
    
    # Сначала суммаризируем стратегию
    strategy_summary = summarize_strategy(strategy_data)
    
    if 'error' in strategy_summary:
        return jsonify(strategy_summary)
    
    # Первый этап: анализ профиля и определение недостающих компетенций
    profile_analysis = analyze_teacher_profile(teacher_data, strategy_summary)
    
    if 'error' in profile_analysis:
        return jsonify(profile_analysis)
    
    # Второй этап: рекомендация курсов
    course_recommendations = recommend_courses(profile_analysis, all_courses)
    
    # Объединяем результаты
    result = {
        **profile_analysis,
        **course_recommendations,
        "strategy_summary": strategy_summary
    }
    
    return jsonify(result)

@app.route('/api/teacher')
def get_teacher():
    """API для получения данных преподавателя"""
    if not teacher_data:
        return jsonify({"error": "Данные преподавателя не найдены"}), 404
    return jsonify(teacher_data)

@app.route('/api/strategy')
def get_strategy():
    """API для получения стратегии университета"""
    if not strategy_data:
        return jsonify({"error": "Данные стратегии не найдены"}), 404
    return jsonify(strategy_data)

@app.route('/api/courses')
def get_courses():
    """API для получения всех курсов"""
    return jsonify(all_courses)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)