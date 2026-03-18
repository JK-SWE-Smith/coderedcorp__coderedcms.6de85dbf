import random
import string

from bs4 import BeautifulSoup
from django import template
from django.db.models.query import QuerySet
from django.forms import ClearableFileInput
from django.utils.html import mark_safe
from wagtail.images import get_image_model
from wagtail.models import Collection

from coderedcms import __version__
from coderedcms import utils
from coderedcms.blocks import CoderedAdvSettings
from coderedcms.forms import SearchForm
from coderedcms.models.snippet_models import Footer
from coderedcms.models.snippet_models import Navbar
from coderedcms.models.wagtailsettings_models import LayoutSettings
from coderedcms.settings import crx_settings as crx_settings_obj
from coderedcms.settings import get_bootstrap_setting


register = template.Library()


@register.filter
def is_advanced_setting(obj):
    return CoderedAdvSettings in (obj.__class__,) + obj.__class__.__bases__


@register.filter
def is_file_form(form):
    return any(
        [isinstance(field.field.widget, ClearableFileInput) for field in form]
    )


@register.simple_tag
def coderedcms_version():
    return __version__


@register.simple_tag
def generate_random_id():
    value = "".join(
        random.choice(string.ascii_letters + string.digits) for n in range(20)
    )
    return "cr-{}".format(value)


@register.simple_tag
def is_menu_item_dropdown(value):
    return len(value.get("sub_links", [])) > 0 or (
        value.get("show_child_links", False)
        and len(value.get("page", []).get_children().live()) > 0
    )


@register.simple_tag(takes_context=True)
def is_active_page(context, curr_page, other_page):
    if hasattr(curr_page, "get_url") and hasattr(other_page, "get_url"):
        curr_url = curr_page.get_url(context["request"])
        other_url = other_page.get_url(context["request"])
        return curr_url == other_url
    return False


@register.simple_tag
def get_pictures(collection_id):
    collection = Collection.objects.get(id=collection_id)
    return get_image_model().objects.filter(collection=collection)


@register.simple_tag(takes_context=True)
@register.simple_tag(takes_context=True)
def get_navbar_css(context):
    """Generate CSS for the navbar based on its configuration."""
    layout = LayoutSettings.for_request(context["request"])
    navbarorderables = layout.site_navbar.all()
    navbars = Navbar.objects.filter(
        navbarorderable__in=navbarorderables
    ).order_by("navbarorderable__order")
    
    css_parts = []
    
    for idx, navbar in enumerate(navbars):
        # Generate a unique ID for each navbar
        navbar_id = f"navbar-{idx}"
        
        # Add custom CSS class if provided
        if hasattr(navbar, 'classname') and navbar.classname:
            css_parts.append(f".{navbar.classname} {{")
        else:
            css_parts.append(f"#{navbar_id} {{")
        
        # Background color
        if hasattr(navbar, 'background_color') and navbar.background_color:
            css_parts.append(f"    background-color: {navbar.background_color};")
        
        # Text color
        if hasattr(navbar, 'text_color') and navbar.text_color:
            css_parts.append(f"    color: {navbar.text_color};")
        
        # Border color
        if hasattr(navbar, 'border_color') and navbar.border_color:
            css_parts.append(f"    border-color: {navbar.border_color};")
        
        css_parts.append("}")
        
        # Fixed top positioning
        if hasattr(navbar, 'is_fixed_top') and navbar.is_fixed_top:
            css_parts.append(f"#{navbar_id}.navbar {{")
            css_parts.append("    position: fixed;")
            css_parts.append("    top: 0;")
            css_parts.append("    right: 0;")
            css_parts.append("    left: 0;")
            css_parts.append("    z-index: 1030;")
            css_parts.append("}")
        
        # Transparent navbar (common for hero sections)
        if hasattr(navbar, 'is_transparent') and navbar.is_transparent:
            css_parts.append(f"#{navbar_id}.navbar {{")
            css_parts.append("    background-color: transparent;")
            css_parts.append("}")
        
        # Custom CSS
        if hasattr(navbar, 'custom_css') and navbar.custom_css:
            css_parts.append(navbar.custom_css)
    
    if css_parts:
        return mark_safe("<style>" + "\n".join(css_parts) + "</style>")
    
    return mark_safe("")


@register.simple_tag(takes_context=True)
def get_navbars(context) -> "QuerySet[Navbar]":
    layout = LayoutSettings.for_request(context["request"])
    navbarorderables = layout.site_navbar.all()
    navbars = Navbar.objects.filter(
        navbarorderable__in=navbarorderables
    ).order_by("navbarorderable__sort_order")
    return navbars


@register.simple_tag(takes_context=True)
def get_footers(context) -> "QuerySet[Footer]":
    layout = LayoutSettings.for_request(context["request"])
    footerorderables = layout.site_footer.all()
    footers = Footer.objects.filter(
        footerorderable__in=footerorderables
    ).order_by("footerorderable__sort_order")
    return footers


@register.simple_tag
def get_searchform(request=None):
    if request.GET:
        return SearchForm(request.GET)
    return SearchForm()


@register.simple_tag
def get_pageform(page, request):
    return page.get_form(request)


@register.simple_tag
def process_form_cell(request, cell):
    if isinstance(cell, str) and cell.startswith(
        crx_settings_obj.CRX_PROTECTED_MEDIA_URL
    ):
        return utils.get_protected_media_link(request, cell, render_link=True)
    if utils.uri_validator(str(cell)):
        return mark_safe("<a href='{0}'>{1}</a>".format(cell, cell))
    return cell


@register.filter
def bootstrap_settings(value):
    return get_bootstrap_setting(value)


@register.simple_tag
def django_setting(value):
    return getattr(crx_settings_obj, value)


@register.simple_tag
def query_update(querydict, key=None, value=None):
    """
    Alters querydict (request.GET) by updating/adding/removing key to value
    """
    get = querydict.copy()
    if key:
        if value:
            get[key] = value
        else:
            try:
                del get[key]
            except KeyError:
                pass
    return get


@register.simple_tag
def render_iframe_from_embed(embed):
    soup = BeautifulSoup(embed.html, "html.parser")
    try:
        iframe_tags = soup.find("iframe")
        iframe_tags["title"] = embed.title
        return mark_safe(soup.prettify())
    except AttributeError:
        pass
    except TypeError:
        pass

    return mark_safe(embed.html)


@register.filter
def map_to_bootstrap_alert(message_tag):
    """
    Converts a message level to a Bootstrap 5 alert class
    """
    message_to_alert_dict = {
        "debug": "primary",
        "info": "info",
        "success": "success",
        "warning": "warning",
        "error": "danger",
    }

    try:
        return message_to_alert_dict[message_tag]
    except KeyError:
        return ""


@register.filter
def get_name_of_class(class_type):
    if hasattr(class_type.__class__, "search_name"):
        return class_type.__class__.search_name
    elif hasattr(class_type.__class__, "_meta") and hasattr(
        class_type.__class__._meta, "verbose_name"
    ):
        return class_type.__class__._meta.verbose_name
    else:
        return class_type.__class__.__name__


@register.filter
def get_plural_name_of_class(class_type):
    if hasattr(class_type.__class__, "search_name_plural"):
        return class_type.__class__.search_name_plural
    elif hasattr(class_type.__class__, "_meta") and hasattr(
        class_type.__class__._meta, "verbose_name_plural"
    ):
        return class_type.__class__._meta.verbose_name_plural
    else:
        return class_type.__class__.__name__ + "s"
