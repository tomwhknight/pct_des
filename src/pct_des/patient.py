"""The entity class (HSMA `Patient`): attributes only, no process logic."""


class Patient:
    def __init__(self, p_id, t_arrival):
        self.id = p_id
        self.t_arrival = t_arrival

        # Latent biology, drawn once at arrival (never seen by clinicians)
        self.curve_type = None  # "low", "responder", "nonresponder"
        self.pct_peak = None  # ug/L
        self.t_peak_h = 0.0  # hours after arrival the curve peaks
        self.half_life_h = None
        self.usual_duration_h = None  # when the course ends without PCT

        # Per-patient random streams (set by Model.sample_patient_biology)
        self.rng_timing = None  # first dose, ward-round times
        self.rng_testing = None  # test timing, repeats, lab turnaround, assay noise
        self.rng_behaviour = None  # result seen, advice followed

        # Antibiotics
        self.t_abx_start = None
        self.t_abx_stop = None
        self.stop_reason = None  # "usual_length" or "pct_advice"
        self.stop_event = None  # SimPy event fired when PCT advice stops the course

        # PCT tests: dicts with t_sample, t_result, value
        self.tests = []
        self.t_first_supporting_result = None  # first result supporting stop is reported

        # Reviews
        self.n_reviews = 0
        self.n_reviews_stop_advice = 0  # reviews where available results supported stop
        self.n_stop_advice_not_seen = 0
        self.n_stop_advice_not_followed = 0
        self.t_first_stop_advice_review = None
