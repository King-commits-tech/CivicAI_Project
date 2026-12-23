from django.core.serializers.json import DjangoJSONEncoder
from jinja2 import Environment
from django.templatetags.static import static
from django.urls import reverse
from django.contrib.messages import get_messages
from jinja2 import pass_context
@pass_context
def flashed(ctx, with_categories=False):
    return [(m.tags,str(m)) for m in get_messages(ctx['request'])]
def environment(**options):
    options.setdefault("autoescape", True)
    env=Environment(**options)
    env.policies["json.dumps_kwargs"] = {"cls": DjangoJSONEncoder, "sort_keys": True}
    env.globals.update(url_for=lambda name, **kw: static(kw['filename']) if name=='static' else reverse(name,kwargs=kw or None),get_flashed_messages=flashed)
    return env
