from rest_framework.metadata import BaseMetadata
from collections import OrderedDict


class CustomMetadata(BaseMetadata):
    def determine_metadata(self, request, view):
        metadata = OrderedDict()
        metadata["renders"] = [
            renderer.media_type for renderer in view.renderer_classes
        ]
        metadata["parses"] = [
            parser.media_type for parser in view.parser_classes
        ]
        return metadata
