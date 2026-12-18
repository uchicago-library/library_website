// Script to initiate myscheduler on each "Schedule Appointment" button on the page:
// id="mysched_<uid>", or data-libcal-uid="<uid>" on the Bootstrap 5 base.
jQuery(document).ready(function() {
  jQuery.getScript("https://api3.libcal.com/js/myscheduler.min.js", function() {
    jQuery('[id^="mysched_"], [data-libcal-uid]').each(function() {
      var idNum = this.getAttribute('data-libcal-uid') || this.id.replace('mysched_', '');
      jQuery(this).LibCalMySched({
        iid: 482,
        lid: 0,
        gid: 0,
        uid: idNum, 
        width: 560, 
        height: 680, 
        title: 'Make an Appointment', 
        domain: 'https://api3.libcal.com'
      });
    });
  });
});
