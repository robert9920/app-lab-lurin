import azure.functions as func

from blueprints import admin, auth, documents, laboratory, photos, quotes
from database import engine
from services.draft_cleanup import clean_deleted_drafts

app = func.FunctionApp(http_auth_level=func.AuthLevel.FUNCTION)
for blueprint in (auth.bp, admin.bp, laboratory.bp, documents.bp, quotes.bp, photos.bp):
    app.register_functions(blueprint)


@app.timer_trigger(schedule="0 */5 * * * *", arg_name="timer", run_on_startup=False, use_monitor=False)
def cleanup_draft_photos(timer: func.TimerRequest):
    with engine().begin() as db:
        clean_deleted_drafts(db)
