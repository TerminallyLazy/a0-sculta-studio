from helpers.extension import Extension


class StopScultaStudio(Extension):
    def execute(self, data: dict, **kwargs):
        args, values = data['args'], data['kwargs']
        name = values.get('plugin_name', args[0] if args else '')
        enabled = values.get('enabled', args[1] if len(args) > 1 else False)
        if name == 'sculta_studio' and not enabled:
            from usr.plugins.sculta_studio import hooks
            hooks.disable()
