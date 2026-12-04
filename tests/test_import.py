from mailroom.subscribers import check_rows

# My prediction was "pata nahi" (I don't know). These answers come from the lab's prompt.
ACCEPTED, REJECTED = check_rows("data/new-signups.csv")


def test_the_model_accepts_maria_sara_tom_ines() -> None:
    names = [subscriber.first_name for subscriber in ACCEPTED]
    assert names == ["Maria", "Sara", "Tom", "Ines"]


def test_the_model_rejects_omar_lena_kofi_hana() -> None:
    names = [rejected.first_name for rejected in REJECTED]
    assert names == ["Omar", "Lena", "Kofi", "Hana"]


def test_each_rejected_row_names_the_field_that_is_wrong() -> None:
    reasons = [rejected.reason for rejected in REJECTED]
    assert "email" in reasons[0]
    assert "consent" in reasons[1]
    assert "group" in reasons[2]
    assert "joined_on" in reasons[3]
