from ic_marathon_app.models import Profile, Workout
from django.core.exceptions import MultipleObjectsReturned
from ic_marathon_app.views import check_badges, WTAPI
from webexteamssdk import ApiError
import os
import datetime


def divide_into_batches(input_list, batch_size):
    """Divide a list into batches of a specified size."""
    for i in range(0, len(input_list), batch_size):
        yield input_list[i : i + batch_size]

is_onsite = os.environ.get("GIFT_MODE", "").strip().lower() == "onsite"
cecs_env_var = "CECS_WHO_JOINED_ONSITE" if is_onsite else "CECS_WHO_JOINED"
distance_to_grant = 10 if is_onsite else 5
event_label = "the special event onsite" if is_onsite else "the special event"
extra_kms_label = "Ten" if is_onsite else "Five"

cecs_who_joined = os.environ.get(cecs_env_var).split(",")

for cec in cecs_who_joined:
    try:
        # get profile
        profile = Profile.objects.get(cec=cec.lower())
        workout = Workout.objects.create(
            belongs_to=profile,
            distance=distance_to_grant,
            time="00:00",
            date_time=str(datetime.datetime.now()),
            photo_evidence=None,
            is_gift=True,
            is_audited=False,
        )
        workout.is_audited = True
        workout.save()
        print(f"user {cec} has been granted the gift")
        check_badges(profile.user)
    except MultipleObjectsReturned:
        # check profile manually
        print(f"duplicated user {cec}, check manually")
    except Profile.DoesNotExist:
        try:
            WTAPI.messages.create(
                toPersonEmail=f"{cec}@cisco.com",
                markdown=f"Hey, you still haven't registered at www.ciscorunning.com. Please complete your profile. Once you have completed your registration, contact 'gpe-reyes-marathon@cisco.com' to get your extra KM.",
            )
        except ApiError as api_error:
            print(f"could not notify {cec} via Webex: {api_error}")
        print(f"profile for user {cec} does not exist")

markdown = f"Hey, thanks for attending {event_label}. \n{extra_kms_label} extra kms have been granted to the following users: "
try:
    WTAPI.messages.create(
        roomId=os.environ.get("WT_ROOMID"),
        markdown=markdown,
    )
except ApiError as api_error:
    print(f"could not post summary message: {api_error}")

batches = list(divide_into_batches(cecs_who_joined, 15))
for batch in batches:
    markdown = ""
    for cec in batch:
        markdown += f"\n- <@personEmail:{cec}@cisco.com>"
    try:
        WTAPI.messages.create(
            roomId=os.environ.get("WT_ROOMID"),
            markdown=markdown,
        )
    except ApiError as api_error:
        print(f"could not post batch message: {api_error}")
