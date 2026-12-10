"""The cast of the demo. Visitors sign in as one of them instead of through the company IdP."""

PEOPLE = {
    "riley": dict(first_name="Riley", role="requester", dept="Engineering",
                  blurb="Requester in Engineering. Raises and submits orders; sees only their own."),
    "maya": dict(first_name="Maya", role="manager", dept="Engineering",
                 blurb="Manages Engineering. Approves up to $10,000 within budget; sees the department."),
    "omar": dict(first_name="Omar", role="manager", dept="Marketing",
                 blurb="Manages Marketing. Cannot see or approve Engineering's orders."),
    "fran": dict(first_name="Fran", role="finance", dept=None,
                 blurb="Finance. Sees everything, approves above $10,000 and over budget."),
}
