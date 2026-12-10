from django.conf import settings
from django.http import JsonResponse
from strawberry.django.views import GraphQLView

from .schema import schema


class ReadOnlyGraphQLView(GraphQLView):
    """Session-authenticated (staff dashboard). Machine clients use REST."""

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({"errors": [{"message": "Authentication required."}]}, status=401)
        return super().dispatch(request, *args, **kwargs)


graphql_view = ReadOnlyGraphQLView.as_view(schema=schema,
                                           graphql_ide="graphiql" if settings.GRAPHQL_GRAPHIQL else None)
