>>> Adds the created message to the schedule. Note that a message must be created before it can be added to the schedule, times are specified in EST/EDT, and you can only schedule posts for the future (e.g. if the time is 5:04, you can't schedule a post for any time prior to or equal to 5:04).**Fields**:
`id_type`: `Channel` to post in a channel, or `User` to DM a member of this server.
`id`: the channel's or member's ID.
`day`: day of post.
`month`: month of post.
`year`: year of post >= current year.
`hour`: hour of post (0-23).
`minute`: minute of post (0-59).**Format**: `/ms add <id_type> <id> <day> <month> <year> <hour> <minute>`

E.g. **/ms add Channel 1143322446909407323 30 1 2023 23 59**
This would post the message on January 30, 2023 at 11:59 PM to the channel with ID 1143322446909407323. If the member of a `User` post doesn't accept DMs from the bot, an error is posted in the channel the post was scheduled from and the post is dropped.