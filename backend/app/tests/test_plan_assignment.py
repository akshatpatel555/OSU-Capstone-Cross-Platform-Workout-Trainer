import asyncio

from backend.app.services.plan_assignment import (
    preview_template_plan_id_for_user,
    assign_plan_for_user_from_latest_survey,
)

USER_ID = "697a88311c0134d52db51bfa" # testuser1@example.com objectId

async def main():
    # 1) Preview what would be assigned
    template_id = await preview_template_plan_id_for_user(user_id=USER_ID)
    print("Preview template_plan_id:", template_id)

    # 2) Actually assign a plan (creates user_plans doc + updates users.active_plan_id)
    new_plan = await assign_plan_for_user_from_latest_survey(user_id=USER_ID)
    print("Created plan id:", new_plan.id)
    print("Assigned template_plan_id:", new_plan.template_plan_id)
    print("Survey id used:", new_plan.survey_id)

if __name__ == "__main__":
    asyncio.run(main())