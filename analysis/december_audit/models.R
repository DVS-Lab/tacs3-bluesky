# Blinded task checks and separate seeded design-based validation.
suppressPackageStartupMessages(library(lme4))
set.seed(20613)
dest <- "audit_private/december"
read.study <- function(file) read.csv(file.path(dest,file), colClasses=c(participant="character"))
results <- list()
evaluate <- function(name, data, formula, logistic=FALSE, source="simulation") {
  model <- if(logistic) glmer(formula, data=data, family=binomial, nAGQ=1,
                               control=glmerControl(optimizer="bobyqa")) else lmer(formula,data=data)
  se <- sqrt(diag(vcov(model)))
  b <- fixef(model)
  results[[name]] <<- data.frame(model=name, source=source, term=names(b), estimate=b,
      low=b-1.96*se,high=b+1.96*se,n=nobs(model),participants=length(unique(data$participant)),
      singular=isSingular(model), warning=paste(model@optinfo$conv$lme4$messages,collapse=" | "))
}
x <- read.study("learning_trials.csv")
x <- subset(x,valid_wsls=="True")
x$win <- x$prev_reward
x$position <- as.numeric(scale(x$trial_num))
evaluate("blinded_stay",x,stay ~ win + position + factor(run) + factor(session) + (1+win|participant),TRUE,"blinded")
y <- subset(read.study("sst_runs.csv"),analysis_eligible=="True")
evaluate("blinded_latency", y, ssrt_ms ~ factor(session) + factor(run) + factor(task_order) + (1|participant),FALSE,"blinded")
# No condition values are joined to study rows. Generate only new observations.
people <- data.frame(participant=sprintf("synthetic_%02d",1:48),cudit=rnorm(48),gsas=rnorm(48),
                     intercept=rnorm(48,0,.65),order=sample(1:6,48,replace=TRUE))
orders <- c("stb","sbt","tsb","tbs","bst","bts")
d <- merge(people,expand.grid(visit=1:3,run=1:2))
d$arm <- substr(orders[d$order],d$visit,d$visit)
d <- subset(d,!(arm=="b" & order==1))
# Eligibility requires a pair for each comparison, independently.
pair <- function(data,first,second) {
  ids <- intersect(data$participant[data$arm==first],data$participant[data$arm==second])
  z <- subset(data, participant %in% ids & arm %in% c(first,second))
  z$treatment <- as.numeric(z$arm==first)
  z
}
d$gsas <- d$gsas-mean(people$gsas)
d$cudit <- d$cudit-mean(people$cudit)
d$ssrt <- 240-20*(d$arm=="b")+10*d$gsas-8*d$gsas*(d$arm=="b")+40*d$intercept+rnorm(nrow(d),0,30)
d$stop <- rbinom(nrow(d),27,.5)
d$arm <- factor(d$arm,levels=c("s","t","b"))
evaluate("sst_h1_joint",d,ssrt ~ arm+factor(visit)+(1|participant))
evaluate("sst_h2_joint",d,ssrt ~ arm+gsas+(1|participant))
evaluate("sst_h3_joint",d,ssrt ~ arm*gsas+(1|participant))
for(other in c("s","t")) {
  f <- pair(d,"b",other)
  evaluate(paste0("sst_h1_b",other),f,ssrt ~ treatment + factor(visit) + (1|participant))
  evaluate(paste0("sst_h2_b",other),f,ssrt ~ treatment + gsas + (1|participant))
  evaluate(paste0("sst_h3_b",other),f,ssrt ~ treatment*gsas + (1|participant))
  evaluate(paste0("stop_b",other),f,cbind(stop,27-stop) ~ treatment + (1|participant),TRUE)
}
for(other in c("s","b")) {
  f <- pair(d,"t",other)
  f <- f[rep(seq_len(nrow(f)),each=120),]
  f$win <- rbinom(nrow(f),1,.6)
  f$stay <- rbinom(nrow(f),1,plogis(.25+1.5*f$win-.45*f$treatment+.2*f$cudit*f$treatment+f$intercept))
  f$shift <- 1-f$stay
  for(out in c("win","loss")) {
    g <- subset(f,win==as.integer(out=="win"))
    g$response <- if(out=="win") g$stay else g$shift
    evaluate(paste0("bandit_h1_t",other,out),g,response ~ treatment + (1|participant),TRUE)
    evaluate(paste0("bandit_h3_t",other,out),g,response ~ treatment*cudit + (1|participant),TRUE)
  }
}
for(valence in c("positive","negative")) {
  a <- unique(d[c("participant","visit","arm","intercept")])
  a$baseline <- rnorm(nrow(a),14,3)
  for(window in c("post","within")) {
    z <- merge(a,data.frame(time=if(window=="post") 0:4 else 1:4))
    z$order <- sample(1:2,nrow(z),replace=TRUE)
    z$elapsed <- z$time*10+runif(nrow(z),0,4)
    z$score <- z$baseline+3*z$intercept+0.5*z$time*(z$arm=="t")+rnorm(nrow(z))
    formula <- if(window=="post") score ~ baseline + arm*factor(time)+(1|participant) else
        score ~ arm*factor(time)+factor(order)+elapsed+(1|participant)
    evaluate(paste("panas",window,valence,sep="_"),z,formula)
  }
}
d$go_rt <- 515+55*d$intercept+rnorm(nrow(d),0,33)
d$correct <- rbinom(nrow(d),64,plogis(3.6+.5*d$intercept))
for(other in c("s","t")) {
  f <- pair(d,"b",other)
  evaluate(paste0("go_rt_b",other),f,go_rt ~ treatment + (1|participant))
  evaluate(paste0("go_accuracy_b",other),f,cbind(correct,64-correct) ~ treatment + (1|participant),TRUE)
}
write.csv(do.call(rbind,results),file.path(dest,"mixed_models.csv"),row.names=FALSE)
