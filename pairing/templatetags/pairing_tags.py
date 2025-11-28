from django import template

register = template.Library()

@register.filter(name='get_session_name')
def get_session_name(session_id):
    from inspection.models import Session
    try:
        session = Session.objects.get(id=session_id)
        return f"{session.name} ({session.code})"
    except Session.DoesNotExist:
        return "Unknown Session"
    
@register.filter(name='get_item')
def get_item(dictionary, key):
    return dictionary.get(key)