import json
import logging
import re
import urllib.error
import urllib.request

from django.conf import settings

from . import links as link_check

logger = logging.getLogger(__name__)

PROVIDERS = [
    {'name': 'Groq', 'key': 'GROQ_API_KEY', 'models': 'GROQ_MODELS',
     'url': 'https://api.groq.com/openai/v1/chat/completions'},
    {'name': 'NVIDIA NIM', 'key': 'NVIDIA_API_KEY', 'models': 'NVIDIA_MODELS',
     'url': 'https://integrate.api.nvidia.com/v1/chat/completions'},
    {'name': 'Gemini', 'key': 'GEMINI_API_KEY', 'models': 'GEMINI_MODELS',
     'url': 'https://generativelanguage.googleapis.com/v1beta/openai/chat/completions'},
]

LINK_RULES = (
    'Each link is an object {"title": "...", "url": "https://...", "type": "video|course|docs|article|practice"}. '
    'Give real, free resources. Invented URLs are worse than no URL, so prefer pages that are stable and well known: '
    'YouTube channel pages of established educators (https://www.youtube.com/@handle), course landing pages '
    '(freeCodeCamp, Khan Academy, MIT OpenCourseWare, Coursera, Google, Microsoft Learn, Kaggle Learn), '
    'official documentation home pages, and practice sites. Avoid specific video IDs and deep article paths '
    'unless you are certain they exist. Use an empty list rather than guessing.'
)

STYLE_RULES = (
    'Write in plain text. Do not use emojis, markdown headings, bold markers or tables. '
    'Be specific, practical and encouraging without exaggeration.'
)

EMOJI = re.compile('[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D]')
THINK = re.compile(r'<think>.*?</think>', re.S)


class AIUnavailable(Exception):
    pass


def clean_text(text):
    text = THINK.sub('', text)
    text = EMOJI.sub('', text)
    text = text.replace('**', '').replace('__', '')
    text = re.sub(r'^\s*#+\s*', '', text, flags=re.M)
    return text.strip()


def parse_json(text):
    text = THINK.sub('', text)
    start = text.find('{')
    if start == -1:
        raise ValueError('response contained no JSON object')
    data, _ = json.JSONDecoder().raw_decode(text, start)  # ignores any text after the object
    return data


def configured_models():
    """(provider, api key, model) for every provider that has a key, in fallback order."""
    for provider in PROVIDERS:
        key = getattr(settings, provider['key']).strip()
        if key:
            for model in getattr(settings, provider['models']):
                yield provider, key, model


def _post(url, key, model, messages, max_tokens):
    body = json.dumps({
        'model': model,
        'messages': messages,
        'temperature': 0.5,
        'max_tokens': max_tokens,
    }).encode()
    request = urllib.request.Request(url, data=body, method='POST', headers={
        'Authorization': f'Bearer {key}',
        'Content-Type': 'application/json',
        'Accept': 'application/json',
        'User-Agent': 'CareerGenie/1.0',
    })
    with urllib.request.urlopen(request, timeout=settings.AI_TIMEOUT) as response:
        data = json.loads(response.read().decode())
    content = (data.get('choices') or [{}])[0].get('message', {}).get('content') or ''
    if not content.strip():
        raise ValueError('empty response')
    return content


def complete(messages, parse=None, max_tokens=1500):
    """Return the first usable answer across providers and models.

    `parse` runs inside the fallback loop, so a model that returns unusable
    output is skipped just like one that errors.
    """
    errors = []
    bad_keys = set()
    for provider, key, model in configured_models():
        if provider['name'] in bad_keys:
            continue
        label = f"{provider['name']} {model}"
        try:
            text = _post(provider['url'], key, model, messages, max_tokens)
            return parse(text) if parse else clean_text(text)
        except urllib.error.HTTPError as exc:
            errors.append(f'{label}: HTTP {exc.code}')
            logger.warning('AI call failed for %s: HTTP %s', label, exc.code)
            if exc.code in (401, 403):
                bad_keys.add(provider['name'])  # other models on this provider would fail too
        except Exception as exc:
            errors.append(f'{label}: {exc}')
            logger.warning('AI call failed for %s: %s', label, exc)
    if not errors:
        raise AIUnavailable('No AI provider is configured. Add GROQ_API_KEY, NVIDIA_API_KEY or GEMINI_API_KEY to .env.')
    raise AIUnavailable('All AI providers failed: ' + '; '.join(errors))


def _ask_json(system, prompt, max_tokens=4000):
    messages = [
        {'role': 'system', 'content': system + ' Reply with a single valid JSON object and nothing else.'},
        {'role': 'user', 'content': prompt},
    ]
    return complete(messages, parse=parse_json, max_tokens=max_tokens)


def _text(value, limit):
    return clean_text(str(value or ''))[:limit]


def _list(value, limit=12):
    if not isinstance(value, list):
        return []
    return [_text(item, 80) for item in value if str(item).strip()][:limit]


def suggest_careers(profile):
    data = _ask_json(
        'You are an experienced career counsellor for students. ' + STYLE_RULES,
        f"""Recommend 5 careers that fit this student. Avoid careers centred on things they dislike
and respect any accessibility needs.

{profile.as_prompt()}

JSON format:
{{"careers": [{{"title": "career name", "summary": "2 sentences on what the job involves",
"reason": "1-2 sentences on why it fits this student specifically",
"key_skills": ["5 core skills"]}}]}}""",
    )
    careers = []
    for item in data.get('careers', [])[:6]:
        if isinstance(item, dict) and str(item.get('title', '')).strip():
            careers.append({
                'title': _text(item['title'], 120),
                'summary': _text(item.get('summary'), 1000),
                'reason': _text(item.get('reason'), 1000),
                'key_skills': ', '.join(_list(item.get('key_skills'), 8)),
            })
    if not careers:
        raise AIUnavailable('The AI did not return any career suggestions. Please try again.')
    return careers


def build_career_plan(profile, title):
    data = _ask_json(
        'You are a career mentor who writes realistic learning plans for students. ' + STYLE_RULES,
        f"""The student has chosen the career: {title}.

{profile.as_prompt()}

Compare their current skills with what the career needs and write a learning roadmap of 6 to 8
ordered steps, starting from their current level. Recommend free resources where possible.

JSON format:
{{"summary": "3 sentences on the role, typical work and entry routes",
"strengths": ["skills they already have that help"],
"skill_gaps": [{{"name": "skill", "reason": "why it matters for this career", "how_to_learn": "concrete way to learn it"}}],
"roadmap": [{{"title": "step title", "description": "what to do and what to produce", "duration": "e.g. 3 weeks",
"links": [4 to 6 learning links for this step]}}]}}

{LINK_RULES}""",
        max_tokens=8000,
    )
    gaps = [
        {
            'name': _text(g.get('name'), 100),
            'reason': _text(g.get('reason'), 600),
            'how_to_learn': _text(g.get('how_to_learn'), 600),
        }
        for g in data.get('skill_gaps', [])[:10]
        if isinstance(g, dict) and str(g.get('name', '')).strip()
    ]
    steps = [
        {
            'title': _text(s.get('title'), 200),
            'description': _text(s.get('description'), 1500),
            'duration': _text(s.get('duration'), 60),
            'links': link_check.clean_links(s.get('links'), limit=6),
            'links_checked': True,
        }
        for s in data.get('roadmap', [])[:10]
        if isinstance(s, dict) and str(s.get('title', '')).strip()
    ]
    if not steps:
        raise AIUnavailable('The AI did not return a roadmap. Please try again.')
    working = {link['url'] for link in link_check.keep_working([link for s in steps for link in s['links']])}
    for step in steps:
        step['links'] = [link for link in step['links'] if link['url'] in working][:4]
    return {
        'summary': _text(data.get('summary'), 1500),
        'strengths': _list(data.get('strengths')),
        'skill_gaps': gaps,
        'roadmap': steps,
    }


def find_step_links(career_title, step):
    """Ask for learning links for one roadmap step and return only the ones that work."""
    data = _ask_json(
        'You recommend free learning resources to students. ' + STYLE_RULES,
        f"""Career: {career_title}
Roadmap step: {step.title}
What the student does in this step: {step.description}

Suggest 5 to 7 learning links for this step.
JSON format: {{"links": [link objects]}}

{LINK_RULES}""",
        max_tokens=3000,
    )
    return link_check.keep_working(link_check.clean_links(data.get('links'), limit=7))[:5]


def assistant_reply(profile, path, history):
    context = profile.as_prompt()
    if path:
        done = [s.title for s in path.steps.all() if s.completed]
        upcoming = [s.title for s in path.steps.all() if not s.completed]
        context += (
            f'\nChosen career: {path.title}'
            f'\nRoadmap progress: {path.progress}%'
            f"\nCompleted steps: {', '.join(done) or 'none yet'}"
            f"\nRemaining steps: {', '.join(upcoming) or 'none'}"
        )
    system = (
        'You are CareerGenie, a career guidance assistant for students. Answer questions about careers, '
        'skills, learning plans, projects, internships, resumes and interviews. Use the student context '
        'below to personalise answers and keep replies under 250 words unless asked for more. '
        'If a question is unrelated to study or careers, briefly steer back. ' + STYLE_RULES +
        '\n\nStudent context:\n' + context
    )
    messages = [{'role': 'system', 'content': system}]
    messages += [{'role': m['role'], 'content': m['content']} for m in history]
    return complete(messages, max_tokens=2000)
