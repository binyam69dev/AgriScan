"""Backend application startup entry point."""

import sys

if __package__:
    from .app import create_app
    from .app.config import ConfigurationError
    from .app.routes.predict import register_prediction_routes
else:
    from app import create_app
    from app.config import ConfigurationError
    from app.routes.predict import register_prediction_routes

try:
    app = create_app()
    register_prediction_routes(app)
except ConfigurationError as exc:
    print(f"ConfigurationError: {exc}", file=sys.stderr)
    raise SystemExit(1)


if __name__ == "__main__":
    app.run(host=app.config["HOST"], port=app.config["PORT"], debug=False)
