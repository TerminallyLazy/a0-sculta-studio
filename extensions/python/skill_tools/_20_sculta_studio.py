from helpers.extension import Extension
from helpers.skill_tools import SkillTool


def make_tool(**kwargs):
    from usr.plugins.sculta_studio.helpers.tool import Sculta
    return Sculta(**kwargs)


class RegisterScultaStudio(Extension):
    def execute(self, bindings, **kwargs):
        bindings['sculta'] = SkillTool('sculta_studio','sculta-modeling',make_tool)
