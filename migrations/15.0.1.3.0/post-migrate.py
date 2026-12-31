import logging

_logger = logging.getLogger(__name__)

# State labels as stored in the chatter tracking: Odoo saves the label in the
# language of the user who made the change, not the 'done' key.
DONE_LABELS = ('Delivered', 'Entregado')


def migrate(cr, version):
    """
    done_date is new on purchase.requisition.custom, so requisitions that were
    already delivered have no date.

    Fill it from the chatter: the last time the state was tracked as changed
    to Delivered. Plain SQL, so neither write_date nor the chatter change.
    Delivered requisitions without that history are left empty.
    """
    if not version:
        return
    cr.execute("""
        UPDATE purchase_requisition_custom r
           SET done_date = h.done_date
          FROM (SELECT m.res_id, MAX(m.date) AS done_date
                  FROM mail_tracking_value tv
                  JOIN mail_message m ON m.id = tv.mail_message_id
                  JOIN ir_model_fields f ON f.id = tv.field
                 WHERE m.model = 'purchase.requisition.custom'
                   AND f.model = 'purchase.requisition.custom' AND f.name = 'state'
                   AND tv.new_value_char IN %s
                 GROUP BY m.res_id) h
         WHERE r.id = h.res_id AND r.state = 'done' AND r.done_date IS NULL
    """, (DONE_LABELS,))
    filled = cr.rowcount
    cr.execute("SELECT COUNT(*) FROM purchase_requisition_custom WHERE state = 'done' AND done_date IS NULL")
    missing = cr.fetchone()[0]
    _logger.info(
        "Filled the delivery date of %s delivered requisition(s) from the chatter; %s delivered requisition(s) have no date.",
        filled, missing)
