from flask import Flask, render_template, request, jsonify, Response
from deep_translator import GoogleTranslator
from gtts import gTTS
import io
import base64
import json
import os
from datetime import datetime, timezone
import pytesseract
from PIL import Image
import fitz  # PyMuPDF
from langdetect import detect, LangDetectException

app = Flask(__name__)
HISTORY_FILE = 'history.json'
MAX_HISTORY = 200

# --- Language Data ---
try:
    supported_langs = GoogleTranslator().get_supported_languages(as_dict=True)
except Exception:
    supported_langs = {'english': 'en', 'spanish': 'es', 'french': 'fr', 'hindi': 'hi', 'tamil': 'ta', 'telugu': 'te'}

language_codes = {name.title(): code for name, code in supported_langs.items()}


# --- Helpers ---
def read_history():
    if not os.path.exists(HISTORY_FILE):
        return []
    try:
        with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, FileNotFoundError):
        return []

def write_history(data):
    with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def add_history_entry(source_lang, target_lang, source_text, translated_text, is_saved=False):
    history = read_history()
    timestamp = datetime.now(timezone.utc).isoformat()
    new_entry = {
        'id': timestamp,
        'source_lang': source_lang,
        'target_lang': target_lang,
        'source_text': source_text,
        'translated_text': translated_text,
        'is_saved': is_saved,
        'timestamp': timestamp
    }
    history.insert(0, new_entry)
    write_history(history[:MAX_HISTORY])
    return new_entry

# --- Cultural Context Functions ---
def analyze_cultural_context(source_text, translated_text, source_lang, target_lang):
    """
    Analyze cultural context for translated text
    This is a simplified version - in a real implementation, you might use an external API
    """
    # This is a mock implementation - in production, you'd use a more sophisticated approach
    tips = []
    
    # Formality analysis
    formality = detect_formality(source_text, translated_text, target_lang)
    if formality:
        tips.append({
            'type': 'formality',
            'level': formality['level'],
            'description': formality['description'],
            'suggestions': formality.get('suggestions', [])
        })
    
    # Cultural norms for specific languages
    cultural_tips = get_cultural_tips(translated_text, target_lang)
    tips.extend(cultural_tips)
    
    # Non-verbal cues for specific phrases
    non_verbal_tips = get_non_verbal_cues(translated_text, target_lang)
    tips.extend(non_verbal_tips)
    
    return tips

def detect_formality(source_text, translated_text, target_lang):
    """Detect formality level of translation"""
    # Simple keyword-based formality detection
    informal_indicators = {
        'en': ['hey', 'what\'s up', 'dude', 'bro', 'man', 'wassup', 'guy'],
        'ja': ['おい', 'ねえ', 'ちゃう', 'だろ', 'じゃん'],
        'ko': ['야', '아', '거든', '잖아'],
        'es': ['tú', 'colega', 'tío', 'che', 'boludo'],
        'fr': ['tu', 'copain', 'mec', 'pote'],
        'hi': ['तू', 'यार', 'भाई', 'अरे'],
        'ta': ['நீ', 'டா', 'டி', 'யா'],
        'te': ['నీవు', 'రా', 'రి', 'య']
    }
    
    formal_indicators = {
        'en': ['sir', 'madam', 'would you', 'could you', 'please'],
        'ja': ['です', 'ます', 'ございます', '様'],
        'ko': ['습니다', '입니다', '세요', '께서'],
        'es': ['usted', 'señor', 'señora', 'por favor'],
        'fr': ['vous', 'monsieur', 'madame', 's\'il vous plaît'],
        'hi': ['आप', 'श्रीमान', 'श्रीमती', 'कृपया'],
        'ta': ['நீங்கள்', 'தாங்கள்', 'ஐயா', 'அம்மா'],
        'te': ['మీరు', 'గారు', 'దయచేసి', 'ప్రభు']
    }
    
    # Check if target language has formality indicators
    if target_lang in informal_indicators:
        text_lower = translated_text.lower()
        source_lower = source_text.lower()
        
        # Count informal indicators
        informal_count = sum(1 for word in informal_indicators[target_lang] if word in text_lower)
        
        # Count formal indicators
        formal_count = sum(1 for word in formal_indicators.get(target_lang, []) if word in text_lower)
        
        # Determine formality level
        if informal_count > formal_count and informal_count > 0:
            return {
                'level': 'informal',
                'description': 'This translation uses informal language suitable for friends and peers.',
                'suggestions': get_formal_alternatives(source_text, target_lang)
            }
        elif formal_count > informal_count and formal_count > 0:
            return {
                'level': 'formal',
                'description': 'This translation uses formal language appropriate for professional contexts.'
            }
    
    return None

def get_formal_alternatives(text, target_lang):
    """Get formal alternatives for informal text"""
    alternatives = {
        'en': {
            'hey': ['Hello', 'Good day', 'Greetings'],
            'what\'s up': ['How are you?', 'How do you do?'],
            'dude': ['Sir/Madam', 'Friend'],
            'thanks': ['Thank you', 'I appreciate it']
        },
        'ja': {
            'おい': ['こんにちは', 'もしもし'],
            'ありがとう': ['ありがとうございます', '感謝します']
        },
        'ko': {
            '야': ['안녕하세요', '여보세요'],
            '고마워': ['감사합니다', '고맙습니다']
        },
        'es': {
            'hola': ['Buenos días', 'Buenas tardes'],
            'gracias': ['Muchas gracias', 'Le agradezco']
        },
        'fr': {
            'salut': ['Bonjour', 'Bonsoir'],
            'merci': ['Je vous remercie', 'Merci beaucoup']
        },
        'hi': {
            'नमस्ते': ['नमस्कार', 'प्रणाम'],
            'धन्यवाद': ['बहुत धन्यवाद', 'आभार']
        },
        'ta': {
            'வணக்கம்': ['வணக்கங்கள்', 'நமஸ்காரம்'],
            'நன்றி': ['மிக்க நன்றி', 'நன்றிகள்']
        },
        'te': {
            'నమస్తే': ['నమస్కారం', 'ప్రణామాలు'],
            'ధన్యవాదాలు': ['చాలా ధన్యవాదాలు', 'కృతజ్ఞతలు']
        }
    }
    
    suggestions = []
    text_lower = text.lower()
    
    if target_lang in alternatives:
        for informal, formal_list in alternatives[target_lang].items():
            if informal in text_lower:
                suggestions.extend(formal_list)
    
    return suggestions

def get_cultural_tips(translated_text, target_lang):
    """Get cultural tips for specific languages"""
    tips = []
    text_lower = translated_text.lower()
    
    # Language-specific cultural tips
    cultural_advice = {
        'ja': [
            {
                'trigger': ['ありがとう', 'thank you', 'thanks'],
                'tip': 'In Japan, it\'s common to bow slightly when saying thank you, especially in formal situations.',
                'tags': ['greeting', 'etiquette']
            },
            {
                'trigger': ['すみません', 'excuse me', 'sorry'],
                'tip': 'This phrase is used both to apologize and to get someone\'s attention in Japan.',
                'tags': ['apology', 'attention']
            }
        ],
        'ko': [
            {
                'trigger': ['감사합니다', 'thank you'],
                'tip': 'In Korea, it\'s polite to receive items or give payment with both hands when saying thank you.',
                'tags': ['etiquette', 'gestures']
            },
            {
                'trigger': ['안녕하세요', 'hello'],
                'tip': 'A slight bow is appropriate when greeting someone in Korea, especially elders or in formal settings.',
                'tags': ['greeting', 'etiquette']
            }
        ],
        'zh-CN': [
            {
                'trigger': ['谢谢', 'thank you'],
                'tip': 'In China, modestly downplaying compliments is common etiquette. Respond to praise with "哪里哪里" (nǎlǐ nǎlǐ - "where where") meaning "I don\'t deserve it".',
                'tags': ['modesty', 'etiquette']
            }
        ],
        'th': [
            {
                'trigger': ['สวัสดี', 'hello'],
                'tip': 'The "wai" (placing palms together in a prayer-like gesture) is the traditional Thai greeting. The height of the hands and depth of the bow depends on the status of the person you\'re greeting.',
                'tags': ['greeting', 'gestures']
            }
        ],
        'ar': [
            {
                'trigger': ['شكرا', 'thank you'],
                'tip': 'In Arab cultures, it\'s common to use elaborate expressions of gratitude. "شكراً جزيلاً" (shukran jazeelan) means "thank you very much" and is often appreciated.',
                'tags': ['greeting', 'etiquette']
            }
        ],
        'hi': [
            {
                'trigger': ['नमस्ते', 'hello', 'namaste'],
                'tip': 'In India, "Namaste" is accompanied by a slight bow with palms pressed together. It shows respect and is appropriate for all occasions.',
                'tags': ['greeting', 'etiquette']
            },
            {
                'trigger': ['धन्यवाद', 'thank you'],
                'tip': 'In Indian culture, it\'s respectful to use titles like "Ji" (e.g., "Dhanyavaad Ji") when thanking elders or people in authority.',
                'tags': ['respect', 'etiquette']
            }
        ],
        'ta': [
            {
                'trigger': ['வணக்கம்', 'hello', 'vanakkam'],
                'tip': 'In Tamil culture, "Vanakkam" is accompanied by a slight bow with palms together. It\'s used for both hello and goodbye.',
                'tags': ['greeting', 'etiquette']
            },
            {
                'trigger': ['நன்றி', 'thank you', 'nandri'],
                'tip': 'Tamilians often show appreciation through actions rather than words. A smile and nod can be as meaningful as saying thank you.',
                'tags': ['appreciation', 'etiquette']
            }
        ],
        'te': [
            {
                'trigger': ['నమస్తే', 'hello', 'namaste'],
                'tip': 'In Telugu culture, "Namaste" is accompanied by a slight bow with palms together. It shows respect to the person you\'re greeting.',
                'tags': ['greeting', 'etiquette']
            },
            {
                'trigger': ['ధన్యవాదాలు', 'thank you', 'dhanyavaadalu'],
                'tip': 'In Andhra and Telangana, people often express gratitude by saying "Chala Dhanyavaadalu" (many thanks) for emphasis.',
                'tags': ['appreciation', 'etiquette']
            }
        ]
    }
    
    if target_lang in cultural_advice:
        for advice in cultural_advice[target_lang]:
            for trigger in advice['trigger']:
                if trigger in text_lower:
                    tips.append({
                        'type': 'cultural_norm',
                        'description': advice['tip'],
                        'tags': advice.get('tags', [])
                    })
                    break
    
    return tips

def get_non_verbal_cues(translated_text, target_lang):
    """Get non-verbal communication cues for specific languages"""
    tips = []
    text_lower = translated_text.lower()
    
    non_verbal_advice = {
        'it': [
            {
                'trigger': ['ciao', 'hello', 'goodbye'],
                'tip': 'Italians often greet with kisses on both cheeks among friends and family. Handshakes are common in business settings.',
                'tags': ['greeting', 'gestures']
            }
        ],
        'fr': [
            {
                'trigger': ['bonjour', 'hello'],
                'tip': 'In France, la bise (cheek kissing) is a common greeting among friends and family. The number of kisses varies by region.',
                'tags': ['greeting', 'gestures']
            }
        ],
        'es': [
            {
                'trigger': ['hola', 'hello'],
                'tip': 'In Spain and Latin America, cheek kissing is a common greeting. In business settings, handshakes are more appropriate.',
                'tags': ['greeting', 'gestures']
            }
        ],
        'jp': [
            {
                'trigger': ['はい', 'yes'],
                'tip': 'In Japan, nodding doesn\'t always mean agreement—it often indicates that the person is listening and understanding.',
                'tags': ['communication', 'gestures']
            }
        ],
        'bg': [
            {
                'trigger': ['да', 'no'],
                'tip': 'In Bulgaria, nodding means "no" and shaking head means "yes"—the opposite of most cultures!',
                'tags': ['communication', 'gestures']
            }
        ],
        'hi': [
            {
                'trigger': ['हाँ', 'yes', 'haan'],
                'tip': 'In India, a side-to-side head movement (like a figure 8) often means "yes" or "I understand", not "no" as in Western cultures.',
                'tags': ['communication', 'gestures']
            }
        ],
        'ta': [
            {
                'trigger': ['ஆமாம்', 'yes', 'aamaam'],
                'tip': 'In Tamil culture, a quick upward nod or raising eyebrows often means "yes" in informal settings.',
                'tags': ['communication', 'gestures']
            }
        ],
        'te': [
            {
                'trigger': ['అవును', 'yes', 'avunu'],
                'tip': 'In Telugu culture, people often tilt their head slightly to the side to indicate "yes" or agreement.',
                'tags': ['communication', 'gestures']
            }
        ]
    }
    
    if target_lang in non_verbal_advice:
        for advice in non_verbal_advice[target_lang]:
            for trigger in advice['trigger']:
                if trigger in text_lower:
                    tips.append({
                        'type': 'non_verbal',
                        'description': advice['tip'],
                        'tags': advice.get('tags', [])
                    })
                    break
    
    return tips

# --- Routes ---
@app.route('/')
def index():
    return render_template('index.html', languages=language_codes)

@app.route('/translate', methods=['POST'])
def translate_and_save():
    try:
        data = request.get_json(force=True)
        text = data.get('text', '') or ''
        source_lang = data.get('source_lang', 'auto') or 'auto'
        target_lang = data.get('target_lang', 'en') or 'en'

        if not text:
            return jsonify({'error': 'No text provided'}), 400

        # Debug print request
        print(f"Requested translation: '{text}' from '{source_lang}' to '{target_lang}'")

        # Auto detect language
        if source_lang == 'auto':
            try:
                detected_lang = detect(text)
                print('Detected language:', detected_lang)
                source_lang = detected_lang
            except LangDetectException as e:
                print('Language detection failed:', e)
                source_lang = 'auto'

        # Prevent translation if source and target languages are identical
        if source_lang == target_lang:
            print("Source and target language are identical, skipping translation.")
            return jsonify({
                'error': 'Source and target languages are identical. Please select different languages to translate.',
                'translated_text': text,
                'audio_data': ''
            }), 400

        # Perform translation, with debug output
        try:
            print(f"Calling GoogleTranslator(source={source_lang}, target={target_lang})...")
            translated_text = GoogleTranslator(source=source_lang, target=target_lang).translate(text=text)
            print('Translated text:', translated_text)
        except Exception as e:
            print('Translation failed:', e)
            return jsonify({
                'error': 'Translation failed: ' + str(e),
                'translated_text': '',
                'audio_data': ''
            }), 500

        entry = add_history_entry(source_lang, target_lang, text, translated_text, is_saved=False)

        # Create TTS audio if possible
        try:
            tts = gTTS(translated_text, lang=target_lang)
            mp3_fp = io.BytesIO()
            tts.write_to_fp(mp3_fp)
            audio_base64 = base64.b64encode(mp3_fp.getvalue()).decode('utf-8')
        except Exception as e:
            print('TTS failed:', e)
            audio_base64 = ''

        return jsonify({
            'id': entry['id'],
            'translated_text': translated_text,
            'audio_data': audio_base64
        })

    except Exception as e:
        print('Translate Error:', e)
        return jsonify({
            'error': str(e),
            'translated_text': '',
            'audio_data': ''
        }), 500

@app.route('/upload', methods=['POST'])
def upload_and_translate():
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file part'}), 400
        file = request.files['file']
        source_lang = request.form.get('source_lang', 'auto') or 'auto'
        target_lang = request.form.get('target_lang', 'en') or 'en'

        if file.filename == '':
            return jsonify({'error': 'No selected file'}), 400

        text_to_translate = ""
        filename = file.filename.lower()

        if filename.endswith(('.png', '.jpg', '.jpeg', '.tiff', '.bmp', '.webp')):
            image = Image.open(file.stream)
            text_to_translate = pytesseract.image_to_string(image)

        elif filename.endswith('.pdf'):
            file.stream.seek(0)
            doc = fitz.open(stream=file.read(), filetype="pdf")
            for page in doc:
                text_to_translate += page.get_text()
            doc.close()

        elif filename.endswith('.txt'):
            text_to_translate = file.read().decode('utf-8', errors='ignore')
        else:
            return jsonify({'error': 'Unsupported file type'}), 400

        if not text_to_translate.strip():
            return jsonify({'source_text': '(No text found in document)', 'translated_text': ''})

        print(f"[Upload] Detected source_lang: {source_lang}, target_lang: {target_lang}, extracted text: {text_to_translate[:100]}")

        if source_lang == 'auto':
            try:
                detected_lang = detect(text_to_translate)
                print('Detected language:', detected_lang)
                source_lang = detected_lang
            except LangDetectException as e:
                print('Language detection failed:', e)
                source_lang = 'auto'

        try:
            translated_text = GoogleTranslator(source=source_lang, target=target_lang).translate(text=text_to_translate)
            print('Translated text:', translated_text)
        except Exception as e:
            print('Translation failed:', e)
            translated_text = "[Translation Error]"

        add_history_entry(source_lang, target_lang, f"[File: {file.filename}]", translated_text, is_saved=False)

        return jsonify({'source_text': text_to_translate, 'translated_text': translated_text})
    except Exception as e:
        print('Upload Error:', e)
        return jsonify({'error': str(e)}), 500

@app.route('/history', methods=['GET'])
def get_history():
    return jsonify(read_history())

@app.route('/saved', methods=['GET'])
def get_saved():
    history = read_history()
    saved = [h for h in history if h.get('is_saved')]
    return jsonify(saved)

@app.route('/toggle-saved/<item_id>', methods=['POST'])
def toggle_saved(item_id):
    history = read_history()
    found = False
    for h in history:
        if h.get('id') == item_id:
            h['is_saved'] = not h.get('is_saved', False)
            found = True
            break
    if found:
        write_history(history)
        return jsonify({'success': True})
    return jsonify({'error': 'Not found'}), 404

@app.route('/culturalcontexttips', methods=['GET'])
def cultural_context_tips():
    tips = [
        "Be aware of cultural nuances in language.",
        "Some phrases may not have direct translations.",
        "Consider the context when translating idioms.",
        "Formal and informal speech can vary greatly between languages.",
        "Cultural references may need adaptation."
    ]
    return jsonify(tips)

@app.route('/cultural-context', methods=['POST'])
def cultural_context():
    try:
        data = request.get_json(force=True)
        source_text = data.get('source_text', '')
        translated_text = data.get('translated_text', '')
        source_lang = data.get('source_lang', '')
        target_lang = data.get('target_lang', '')
        
        if not translated_text:
            return jsonify({'error': 'No translated text provided'}), 400
        
        tips = analyze_cultural_context(source_text, translated_text, source_lang, target_lang)
        
        return jsonify({'tips': tips})
    
    except Exception as e:
        print('Cultural context error:', e)
        return jsonify({'error': str(e)}), 500

@app.route('/delete/<item_id>', methods=['POST'])
def delete_item(item_id):
    history = read_history()
    new = [h for h in history if h.get('id') != item_id]
    if len(new) == len(history):
        return jsonify({'error': 'Not found'}), 404
    write_history(new)
    return jsonify({'success': True})

@app.route('/clear-history', methods=['POST'])
def clear_history():
    write_history([])
    return jsonify({'success': True})

if __name__ == '__main__':
    app.run(debug=True)