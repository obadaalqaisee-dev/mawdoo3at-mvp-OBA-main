from django import template

from risk.texts import t

register = template.Library()
register.simple_tag(t, name="t")
