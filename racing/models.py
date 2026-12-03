from django.db import models
from django.utils.text import slugify


class Team(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True, blank=True)
    nationality = models.CharField(max_length=60, blank=True)
    color = models.CharField(max_length=7, default="#e10600", help_text="Hex color, e.g. #e10600")
    car_model = models.FileField(upload_to="car_models/", blank=True)
    jolpica_id = models.CharField(max_length=50, unique=True, null=True, blank=True)
    is_active = models.BooleanField(default=False)    

    class Meta:
        ordering = ["name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Driver(models.Model):
    first_name = models.CharField(max_length=60)
    last_name = models.CharField(max_length=60)
    slug = models.SlugField(unique=True, blank=True)
    code = models.CharField(max_length=3, blank=True)
    number = models.PositiveSmallIntegerField(null=True, blank=True)
    nationality = models.CharField(max_length=60, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    photo = models.ImageField(upload_to="drivers/", blank=True)
    team = models.ForeignKey(Team, null=True, blank=True, on_delete=models.SET_NULL, related_name="drivers")
    jolpica_id = models.CharField(max_length=50, unique=True, null=True, blank=True)
    is_active = models.BooleanField(default=False)    

    class Meta:
        ordering = ["last_name", "first_name"]

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.full_name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.full_name


class Circuit(models.Model):
    name = models.CharField(max_length=120)
    slug = models.SlugField(unique=True, blank=True)
    locality = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, blank=True)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    length_km = models.DecimalField(max_digits=5, decimal_places=3, null=True, blank=True)
    turns_count = models.PositiveSmallIntegerField(null=True, blank=True)    
    jolpica_id = models.CharField(max_length=50, unique=True, null=True, blank=True)

    class Meta:
        ordering = ["name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Race(models.Model):
    season = models.PositiveSmallIntegerField(db_index=True)
    round = models.PositiveSmallIntegerField()
    name = models.CharField(max_length=150)
    slug = models.SlugField(blank=True)
    circuit = models.ForeignKey(Circuit, on_delete=models.PROTECT, related_name="races")
    date = models.DateField(db_index=True)
    jolpica_id = models.CharField(max_length=50, unique=True, null=True, blank=True)

    class Meta:
        ordering = ["-season", "round"]
        constraints = [
            models.UniqueConstraint(fields=["season", "round"], name="unique_season_round"),
            models.UniqueConstraint(fields=["season", "slug"], name="unique_season_slug"),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.season} {self.name}"


class RaceSession(models.Model):
    class SessionType(models.TextChoices):
        FP1 = "FP1", "Free Practice 1"
        FP2 = "FP2", "Free Practice 2"
        FP3 = "FP3", "Free Practice 3"
        SPRINT_QUALI = "SQ", "Sprint Qualifying"
        SPRINT = "SPRINT", "Sprint"
        QUALIFYING = "Q", "Qualifying"
        RACE = "R", "Race"

    race = models.ForeignKey(Race, on_delete=models.CASCADE, related_name="sessions")
    session_type = models.CharField(max_length=10, choices=SessionType.choices)
    start_time = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["start_time"]
        constraints = [
            models.UniqueConstraint(fields=["race", "session_type"], name="unique_race_session_type"),
        ]

    def __str__(self):
        return f"{self.race} - {self.get_session_type_display()}"


class RaceResult(models.Model):
    class ResultStatus(models.TextChoices):
        FINISHED = "finished", "Finished"
        LAPPED = "lapped", "Lapped"
        RETIRED = "retired", "Retired"
        DISQUALIFIED = "disqualified", "Disqualified"
        DID_NOT_START = "dns", "Did not start"
    
    status = models.CharField(max_length=20, choices=ResultStatus.choices, blank=True)
    
    race = models.ForeignKey(Race, on_delete=models.CASCADE, related_name="results")
    driver = models.ForeignKey(Driver, on_delete=models.PROTECT, related_name="results")
    team = models.ForeignKey(Team, null=True, blank=True, on_delete=models.SET_NULL, related_name="results")
    grid = models.PositiveSmallIntegerField(null=True, blank=True)
    position = models.PositiveSmallIntegerField(null=True, blank=True)
    position_text = models.CharField(max_length=3, blank=True)
    points = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    laps = models.PositiveSmallIntegerField(null=True, blank=True)
    fastest_lap = models.BooleanField(default=False)
    finish_time = models.CharField(max_length=20, blank=True)
    fastest_lap_time = models.CharField(max_length=12, blank=True)    
    status = models.CharField(max_length=100, blank=True)
    sprint_points = models.DecimalField(max_digits=5, decimal_places=2, default=0)    

    class Meta:
        ordering = ["race", "position"]
        constraints = [
            models.UniqueConstraint(fields=["race", "driver"], name="unique_race_driver"),
        ]

    def __str__(self):
        return f"{self.race} - {self.driver} (P{self.position})"
    
    
class SyncLog(models.Model):
    class Status(models.TextChoices):
        SUCCESS = "success", "Success"
        FAILED = "failed", "Failed"

    sync_type = models.CharField(max_length=30, default="jolpica")
    status = models.CharField(max_length=10, choices=Status.choices)
    items_updated = models.PositiveIntegerField(default=0)
    summary = models.TextField(blank=True)
    started_at = models.DateTimeField()
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-started_at"]

    def __str__(self):
        return f"{self.sync_type} {self.status} at {self.started_at:%Y-%m-%d %H:%M}"